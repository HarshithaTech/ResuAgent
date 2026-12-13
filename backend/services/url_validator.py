import asyncio
import re
from dataclasses import dataclass
from typing import Iterable, List, Optional
from urllib.parse import parse_qs, urlparse

import httpx

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# Platforms where a bare root URL ("/" with no path or query) is too generic
GENERIC_ROOT_DOMAINS = {
    "youtube.com",
    "www.youtube.com",
    "youtu.be",
    "w3schools.com",
    "www.w3schools.com",
    "freecodecamp.org",
    "www.freecodecamp.org",
    "geeksforgeeks.org",
    "www.geeksforgeeks.org",
    "learn.microsoft.com",
    "developer.mozilla.org",
    "dev.to",
    "github.com",
    "devdocs.io",
    "coursera.org",
    "www.coursera.org",
    "edx.org",
    "www.edx.org",
    "kaggle.com",
    "www.kaggle.com",
}

# Domains that are primarily paid or subscription-gated
PAID_DOMAINS = {
    "udemy.com",
    "www.udemy.com",
    "pluralsight.com",
    "www.pluralsight.com",
    "educative.io",
    "www.educative.io",
    "skillshare.com",
    "www.skillshare.com",
    "masterclass.com",
    "www.masterclass.com",
    "oreilly.com",
    "www.oreilly.com",
    "datacamp.com",
    "www.datacamp.com",
    "frontendmasters.com",
    "www.frontendmasters.com",
    "egghead.io",
    "zerotomastery.io",
    "teamtreehouse.com",
    "linkedin.com",
    "www.linkedin.com",
}

PAID_URL_PATH_HINTS = (
    "/pricing",
    "/subscribe",
    "/checkout",
    "/pro/",
    "/plus/",
)

SOFT_404_PATTERNS = (
    "page not found",
    "404 not found",
    "404 - page not found",
    "error 404",
    "this page could not be found",
    "the page you requested cannot be found",
    "sorry, we couldn't find that page",
    "we can't find the page you're looking for",
)

YOUTUBE_UNAVAILABLE_PATTERNS = (
    "this playlist is unavailable",
    "this playlist does not exist",
    "video unavailable",
    "this video isn't available anymore",
    "this video is unavailable",
    "this video has been removed",
    "this video is private",
)


@dataclass
class ValidationResult:
    url: str
    final_url: str
    status: str  # "valid" | "uncertain" | "invalid"
    http_status: Optional[int] = None
    reason: str = ""

    @property
    def is_usable(self) -> bool:
        return self.status in ("valid", "uncertain")


def is_well_formed_url(url: str) -> bool:
    """Check whether a string is a syntactically valid external HTTP(S) URL."""
    if not url or not isinstance(url, str):
        return False
    cleaned = url.strip()
    if any(ch.isspace() for ch in cleaned):
        return False
    if any(token in cleaned for token in ("<", ">", "{", "}", "example.com", "placeholder")):
        return False

    try:
        parsed = urlparse(cleaned)
    except ValueError:
        return False

    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc or "." not in parsed.netloc:
        return False
    host = parsed.hostname or ""
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0"):
        return False
    return True


def is_generic_homepage(url: str) -> bool:
    """Return True if the URL points to a bare platform homepage rather than a specific resource."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").strip("/")
    if host in GENERIC_ROOT_DOMAINS and not path and not parsed.query:
        return True
    return False


def is_paid_domain_or_url(url: str, title: str = "", snippet: str = "") -> bool:
    """Filter out known paid/subscription-only platforms and paywalled URLs."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if host in PAID_DOMAINS or any(host.endswith("." + d) for d in PAID_DOMAINS):
        return True

    path_lower = (parsed.path or "").lower()
    if any(hint in path_lower for hint in PAID_URL_PATH_HINTS):
        return True

    # Codecademy free vs pro
    if "codecademy.com" in host and "/pro" in path_lower:
        return True

    combined_text = f"{title} {snippet}".lower()
    paid_phrases = (
        "buy this course",
        "paid course",
        "subscription required",
        "start your free trial",
        "enroll for $",
    )
    return any(phrase in combined_text for phrase in paid_phrases)


def is_youtube_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be")


def _extract_youtube_target(url: str) -> Optional[str]:
    """Normalize YouTube watch/playlist URLs for oEmbed checking."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host == "youtu.be":
        vid = parsed.path.strip("/").split("/")[0]
        return f"https://www.youtube.com/watch?v={vid}" if vid else None

    qs = parse_qs(parsed.query)
    if "v" in qs and qs["v"]:
        return f"https://www.youtube.com/watch?v={qs['v'][0]}"
    if "list" in qs and qs["list"]:
        return f"https://www.youtube.com/playlist?list={qs['list'][0]}"
    if parsed.path.startswith("/shorts/"):
        vid = parsed.path.split("/shorts/")[1].split("/")[0]
        return f"https://www.youtube.com/watch?v={vid}" if vid else None
    return url


async def _validate_youtube_url(
    client: httpx.AsyncClient, url: str, timeout: float
) -> ValidationResult:
    """Validate YouTube videos and playlists using oEmbed and lightweight page checks."""
    canonical = _extract_youtube_target(url)
    if not canonical:
        return ValidationResult(url=url, final_url=url, status="invalid", reason="Malformed YouTube URL")

    oembed_url = "https://www.youtube.com/oembed"
    try:
        resp = await client.get(
            oembed_url,
            params={"url": canonical, "format": "json"},
            timeout=timeout,
        )
        if resp.status_code == 200:
            return ValidationResult(
                url=url,
                final_url=canonical,
                status="valid",
                http_status=200,
                reason="YouTube oEmbed verified",
            )
        if resp.status_code in (400, 401, 404):
            return ValidationResult(
                url=url,
                final_url=canonical,
                status="invalid",
                http_status=resp.status_code,
                reason="YouTube video or playlist unavailable",
            )
        if resp.status_code in (403, 429, 503):
            return ValidationResult(
                url=url,
                final_url=canonical,
                status="uncertain",
                http_status=resp.status_code,
                reason="YouTube rate-limited or restricted check",
            )
    except (httpx.TimeoutException, httpx.ConnectError):
        # Fall through to lightweight page check or uncertain
        pass
    except Exception:
        pass

    # Fallback lightweight HTML check for unavailable playlist/video messages
    try:
        page_resp = await client.get(canonical, timeout=timeout, follow_redirects=True)
        final_url = str(page_resp.url)
        if page_resp.status_code in (404, 410):
            return ValidationResult(
                url=url,
                final_url=final_url,
                status="invalid",
                http_status=page_resp.status_code,
                reason="YouTube page not found",
            )
        if page_resp.status_code == 200:
            snippet = page_resp.text[:30000].lower()
            if any(pat in snippet for pat in YOUTUBE_UNAVAILABLE_PATTERNS):
                return ValidationResult(
                    url=url,
                    final_url=final_url,
                    status="invalid",
                    http_status=200,
                    reason="YouTube video or playlist is unavailable",
                )
            return ValidationResult(
                url=url,
                final_url=final_url,
                status="valid",
                http_status=200,
                reason="YouTube page reachable",
            )
        return ValidationResult(
            url=url,
            final_url=final_url,
            status="uncertain",
            http_status=page_resp.status_code,
            reason=f"YouTube returned HTTP {page_resp.status_code}",
        )
    except httpx.TimeoutException:
        return ValidationResult(
            url=url, final_url=canonical, status="uncertain", reason="YouTube request timed out"
        )
    except httpx.RequestError as exc:
        return ValidationResult(
            url=url, final_url=canonical, status="invalid", reason=f"Network error: {type(exc).__name__}"
        )


def _looks_like_soft_404(html_snippet: str) -> bool:
    lower = html_snippet.lower()
    title_match = re.search(r"<title[^>]*>(.*?)</title>", lower, re.DOTALL)
    title = title_match.group(1).strip() if title_match else ""
    if any(pat in title for pat in SOFT_404_PATTERNS):
        return True
    # Also check visible heading/body snippet if very short or explicit
    for pat in ("404 not found", "page not found", "this page could not be found"):
        if pat in lower[:4000]:
            return True
    return False


async def validate_url(
    url: str,
    client: Optional[httpx.AsyncClient] = None,
    timeout: float = 6.0,
) -> ValidationResult:
    """
    Validate a single learning resource URL:
    - Checks syntax & rejects generic homepages
    - Checks YouTube availability via oEmbed / page inspection
    - Follows redirects and checks HTTP status + soft-404s
    - Treats anti-bot (403/429) and timeouts as 'uncertain' rather than definitively broken
    """
    if not is_well_formed_url(url):
        return ValidationResult(url=url, final_url=url, status="invalid", reason="Malformed URL")

    cleaned = url.strip()
    if is_generic_homepage(cleaned):
        return ValidationResult(
            url=cleaned, final_url=cleaned, status="invalid", reason="Generic homepage URL"
        )

    owns_client = client is None
    if owns_client:
        client = httpx.AsyncClient(
            headers={"User-Agent": DEFAULT_USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
            follow_redirects=True,
            timeout=timeout,
        )

    try:
        if is_youtube_url(cleaned):
            return await _validate_youtube_url(client, cleaned, timeout)

        # Try HEAD first to minimize bandwidth
        try:
            head_resp = await client.head(cleaned, timeout=timeout, follow_redirects=True)
            final_url = str(head_resp.url)
            code = head_resp.status_code

            if 200 <= code < 300:
                return ValidationResult(
                    url=cleaned, final_url=final_url, status="valid", http_status=code, reason="HTTP HEAD OK"
                )
            if code in (404, 410):
                return ValidationResult(
                    url=cleaned, final_url=final_url, status="invalid", http_status=code, reason=f"HTTP {code}"
                )
            # For 403, 405, 429, 501, etc., fall back to lightweight GET
        except httpx.TimeoutException:
            return ValidationResult(
                url=cleaned, final_url=cleaned, status="uncertain", reason="HEAD request timed out"
            )
        except httpx.ConnectError:
            return ValidationResult(
                url=cleaned, final_url=cleaned, status="invalid", reason="DNS or connection failed"
            )
        except httpx.RequestError:
            # Try GET before giving up
            pass

        # Lightweight GET fallback
        try:
            async with client.stream("GET", cleaned, timeout=timeout, follow_redirects=True) as resp:
                final_url = str(resp.url)
                code = resp.status_code

                if code in (404, 410, 400):
                    return ValidationResult(
                        url=cleaned,
                        final_url=final_url,
                        status="invalid",
                        http_status=code,
                        reason=f"HTTP {code}",
                    )
                if code in (403, 429, 503):
                    return ValidationResult(
                        url=cleaned,
                        final_url=final_url,
                        status="uncertain",
                        http_status=code,
                        reason=f"Anti-bot or rate-limit HTTP {code}",
                    )
                if 500 <= code < 600:
                    return ValidationResult(
                        url=cleaned,
                        final_url=final_url,
                        status="uncertain",
                        http_status=code,
                        reason=f"Server error HTTP {code}",
                    )
                if 200 <= code < 300:
                    chunks = []
                    total_bytes = 0
                    async for chunk in resp.aiter_bytes(4096):
                        chunks.append(chunk)
                        total_bytes += len(chunk)
                        if total_bytes >= 16384:
                            break
                    snippet = b"".join(chunks).decode("utf-8", errors="ignore")
                    if _looks_like_soft_404(snippet):
                        return ValidationResult(
                            url=cleaned,
                            final_url=final_url,
                            status="invalid",
                            http_status=code,
                            reason="Soft 404 detected in page content",
                        )
                    return ValidationResult(
                        url=cleaned,
                        final_url=final_url,
                        status="valid",
                        http_status=code,
                        reason="HTTP GET OK",
                    )

                return ValidationResult(
                    url=cleaned,
                    final_url=final_url,
                    status="uncertain",
                    http_status=code,
                    reason=f"Unexpected HTTP {code}",
                )
        except httpx.TimeoutException:
            return ValidationResult(
                url=cleaned, final_url=cleaned, status="uncertain", reason="GET request timed out"
            )
        except httpx.ConnectError:
            return ValidationResult(
                url=cleaned, final_url=cleaned, status="invalid", reason="Connection failed"
            )
        except httpx.RequestError as exc:
            return ValidationResult(
                url=cleaned,
                final_url=cleaned,
                status="uncertain",
                reason=f"Transient network error: {type(exc).__name__}",
            )
    finally:
        if owns_client:
            await client.aclose()


async def validate_urls(
    urls: Iterable[str],
    timeout: float = 6.0,
    max_concurrency: int = 8,
) -> List[ValidationResult]:
    """Validate a list of URLs concurrently with bounded concurrency."""
    url_list = list(urls)
    if not url_list:
        return []

    semaphore = asyncio.Semaphore(max_concurrency)
    async with httpx.AsyncClient(
        headers={"User-Agent": DEFAULT_USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
        follow_redirects=True,
        timeout=timeout,
    ) as client:
        async def _bounded(u: str) -> ValidationResult:
            async with semaphore:
                return await validate_url(u, client=client, timeout=timeout)

        return await asyncio.gather(*(_bounded(u) for u in url_list))

import asyncio
import html
import os
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
from dotenv import load_dotenv

from .url_validator import (
    DEFAULT_USER_AGENT,
    is_generic_homepage,
    is_paid_domain_or_url,
    is_well_formed_url,
    validate_urls,
)

load_dotenv()

# Trusted educational domains ranked by priority for free learning
PLATFORM_MAP = {
    "learn.microsoft.com": ("Microsoft Learn", "Documentation", 10),
    "docs.python.org": ("Python Official Docs", "Documentation", 10),
    "react.dev": ("React Official Docs", "Documentation", 10),
    "fastapi.tiangolo.com": ("FastAPI Official Docs", "Documentation", 10),
    "pytorch.org": ("PyTorch Official Docs", "Documentation", 10),
    "tensorflow.org": ("TensorFlow Official Docs", "Documentation", 10),
    "www.tensorflow.org": ("TensorFlow Official Docs", "Documentation", 10),
    "python.langchain.com": ("LangChain Official Docs", "Documentation", 10),
    "docs.langchain.com": ("LangChain Official Docs", "Documentation", 10),
    "scikit-learn.org": ("scikit-learn Official Docs", "Documentation", 10),
    "docs.docker.com": ("Docker Official Docs", "Documentation", 10),
    "kubernetes.io": ("Kubernetes Official Docs", "Documentation", 10),
    "developer.mozilla.org": ("MDN Web Docs", "Documentation", 10),
    "w3schools.com": ("W3Schools", "Tutorial", 9),
    "www.w3schools.com": ("W3Schools", "Tutorial", 9),
    "freecodecamp.org": ("freeCodeCamp", "Course", 9),
    "www.freecodecamp.org": ("freeCodeCamp", "Course", 9),
    "youtube.com": ("YouTube", "Video", 9),
    "www.youtube.com": ("YouTube", "Video", 9),
    "youtu.be": ("YouTube", "Video", 9),
    "kaggle.com": ("Kaggle Learn", "Course", 8),
    "www.kaggle.com": ("Kaggle Learn", "Course", 8),
    "huggingface.co": ("Hugging Face", "Documentation", 9),
    "realpython.com": ("Real Python", "Tutorial", 8),
    "geeksforgeeks.org": ("GeeksforGeeks", "Tutorial", 7),
    "www.geeksforgeeks.org": ("GeeksforGeeks", "Tutorial", 7),
    "dev.to": ("DEV Community", "Tutorial", 6),
    "github.com": ("GitHub", "Tutorial", 7),
}

TRUSTED_SEARCH_DOMAINS = [
    "docs.python.org",
    "learn.microsoft.com",
    "developer.mozilla.org",
    "w3schools.com",
    "freecodecamp.org",
    "geeksforgeeks.org",
    "youtube.com",
    "react.dev",
    "fastapi.tiangolo.com",
    "pytorch.org",
    "tensorflow.org",
    "scikit-learn.org",
    "python.langchain.com",
    "huggingface.co",
    "docs.docker.com",
    "kubernetes.io",
    "realpython.com",
    "kaggle.com",
]

REPUTABLE_YOUTUBE_CHANNELS = {
    "freecodecamp.org",
    "programming with mosh",
    "corey schafer",
    "tech with tim",
    "traversy media",
    "krish naik",
    "andrej karpathy",
    "3blue1brown",
    "cs50",
    "microsoft developer",
    "microsoft azure",
    "fireship",
    "statquest with josh starmer",
    "sentdex",
    "codebasics",
    "net ninja",
    "academind",
    "deeplearningai",
    "hugging face",
    "langchain",
    "nicholas renotte",
    "campusx",
    "neuralnine",
    "arjancodes",
    "web dev simplified",
    "keith galli",
    "dave gray",
    "patrick loeber",
}

# Package registry mappings for official documentation lookup (PyPI / npm)
PYPI_PACKAGE_HINTS = {
    "fastapi": "fastapi",
    "langchain": "langchain",
    "pytorch": "torch",
    "tensorflow": "tensorflow",
    "scikit-learn": "scikit-learn",
    "machine learning": "scikit-learn",
    "deep learning": "torch",
    "generative ai": "transformers",
    "pandas": "pandas",
    "numpy": "numpy",
    "django": "django",
    "flask": "flask",
    "pydantic": "pydantic",
}

NPM_PACKAGE_HINTS = {
    "react": "react",
    "typescript": "typescript",
    "tailwind": "tailwindcss",
    "tailwindcss": "tailwindcss",
    "next.js": "next",
    "nextjs": "next",
    "node.js": "express",
}

# In-memory TTL cache for public XML feeds/sitemaps
_CACHE: Dict[str, Tuple[float, object]] = {}
_CACHE_TTL_SECONDS = 3600


@dataclass
class CandidateResource:
    name: str
    platform: str
    type: str  # "Video" | "Playlist" | "Documentation" | "Tutorial" | "Course"
    url: str
    skill: str
    description: str
    thumbnail: Optional[str] = None
    trust_score: int = 5
    validation_status: str = "pending"

    def to_dict(self) -> Dict:
        return asdict(self)


def infer_platform_and_type(url: str, title: str = "") -> Tuple[str, str, int]:
    """Infer human-readable platform name, resource type, and trust score from URL/title."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()

    if host in PLATFORM_MAP:
        platform, rtype, trust = PLATFORM_MAP[host]
        if "youtube" in host and "/playlist" in (parsed.path or "").lower():
            rtype = "Playlist"
        return (platform, rtype, trust)

    for domain, info in PLATFORM_MAP.items():
        if host.endswith("." + domain):
            return info

    lower_url = url.lower()
    lower_title = title.lower()
    if host.startswith("docs.") or "/docs/" in lower_url or "documentation" in lower_title:
        clean_host = host.replace("docs.", "").replace("www.", "").split(".")[0].title()
        return (f"{clean_host} Docs", "Documentation", 8)
    if "youtube" in host:
        rtype = "Playlist" if "/playlist" in lower_url else "Video"
        return ("YouTube", rtype, 8)
    if "course" in lower_title or "bootcamp" in lower_title:
        clean_host = host.replace("www.", "").split(".")[0].title()
        return (clean_host, "Course", 6)

    clean_host = host.replace("www.", "")
    return (clean_host, "Tutorial", 5)


def canonicalize_url(url: str) -> str:
    """Normalize URL for deduplication (strip tracking params and trailing slash)."""
    parsed = urlparse(url.strip())
    filtered_qs = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in ("ref", "source")
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (
            parsed.scheme.lower(),
            (parsed.netloc or "").lower(),
            path,
            "",
            urlencode(filtered_qs),
            "",
        )
    )


def _skill_to_devto_tag(skill: str) -> str:
    mapping = {
        "machine learning": "machinelearning",
        "deep learning": "deeplearning",
        "generative ai": "generativeai",
        "ci/cd": "cicd",
        "rest api": "api",
        "system design": "systemdesign",
    }
    lower = skill.strip().lower()
    if lower in mapping:
        return mapping[lower]
    return re.sub(r"[^a-z0-9]", "", lower)


def _skill_tokens(skill: str) -> List[str]:
    return [t for t in re.split(r"[^a-z0-9]+", skill.lower()) if len(t) >= 2]


class ResourceRetriever:
    """
    Retrieves real, free learning resources dynamically from official/permitted search APIs
    and verifies every URL before returning candidates.
    """

    def __init__(self, timeout: float = 7.0):
        load_dotenv()
        self.timeout = timeout
        self.tavily_api_key = os.getenv("TAVILY_API_KEY", "").strip()
        self.serper_api_key = os.getenv("SERPER_API_KEY", "").strip()
        self.youtube_api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
        self.github_token = os.getenv("GITHUB_TOKEN", "").strip()

    async def retrieve_for_skills(
        self,
        missing_skills: List[str],
        target_role: str = "",
        search_queries: Optional[Dict[str, str]] = None,
        max_candidates_per_skill: int = 5,
    ) -> List[CandidateResource]:
        """
        Query available search providers concurrently for the given missing skills,
        filter out paid/generic/invalid URLs, and return verified CandidateResource objects.
        """
        skills = [s.strip() for s in missing_skills if s and s.strip()][:5]
        if not skills and target_role:
            skills = [target_role.strip()]
        if not skills:
            return []

        queries = search_queries or {}
        raw_candidates: List[CandidateResource] = []

        async with httpx.AsyncClient(
            headers={"User-Agent": DEFAULT_USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
            follow_redirects=True,
            timeout=self.timeout,
        ) as client:
            tasks = []
            for skill in skills:
                query = queries.get(skill) or (
                    f"{skill} {target_role} tutorial" if target_role else f"{skill} tutorial"
                )
                if self.youtube_api_key:
                    tasks.append(self._search_youtube_api(client, skill, query))
                if self.tavily_api_key:
                    tasks.append(self._search_tavily(client, skill, query))
                if self.serper_api_key:
                    tasks.append(self._search_serper(client, skill, query))

                # Always-available official / permitted public interfaces
                tasks.append(self._search_microsoft_learn(client, skill))
                tasks.append(self._search_official_package_docs(client, skill))
                tasks.append(self._search_w3schools_sitemap(client, skill))
                tasks.append(self._search_freecodecamp_rss(client, skill))
                tasks.append(self._search_mdn(client, skill))
                tasks.append(self._search_devto(client, skill))
                tasks.append(self._search_github(client, skill))

            results = await asyncio.gather(*tasks, return_exceptions=True)
            for res in results:
                if isinstance(res, list):
                    raw_candidates.extend(res)

        # Deduplicate, filter generic/paid/malformed before live URL validation
        deduped: Dict[str, CandidateResource] = {}
        for cand in raw_candidates:
            if not is_well_formed_url(cand.url):
                continue
            if is_generic_homepage(cand.url):
                continue
            if is_paid_domain_or_url(cand.url, cand.name, cand.description):
                continue

            canon = canonicalize_url(cand.url)
            if canon not in deduped or cand.trust_score > deduped[canon].trust_score:
                deduped[canon] = cand

        # Keep balanced candidates per skill & platform before HTTP validation
        per_skill_bucket: Dict[str, List[CandidateResource]] = {}
        for cand in sorted(deduped.values(), key=lambda c: c.trust_score, reverse=True):
            bucket = per_skill_bucket.setdefault(cand.skill, [])
            if len(bucket) < max_candidates_per_skill + 2:
                bucket.append(cand)

        to_validate: List[CandidateResource] = []
        for bucket in per_skill_bucket.values():
            to_validate.extend(bucket)

        if not to_validate:
            return []

        # YouTube items already verified via YouTube Data API v3 videos.list / playlists.list
        need_http_check = [c for c in to_validate if c.validation_status != "valid"]
        already_verified = [c for c in to_validate if c.validation_status == "valid"]

        if need_http_check:
            validation_results = await validate_urls(
                [c.url for c in need_http_check],
                timeout=6.0,
                max_concurrency=8,
            )
            for cand, vres in zip(need_http_check, validation_results):
                if vres.is_usable:
                    cand.url = vres.final_url or cand.url
                    cand.validation_status = vres.status
                    already_verified.append(cand)

        already_verified.sort(
            key=lambda c: (1 if c.validation_status == "valid" else 0, c.trust_score),
            reverse=True,
        )
        return already_verified

    async def _search_youtube_api(
        self, client: httpx.AsyncClient, skill: str, query: str
    ) -> List[CandidateResource]:
        """
        Search YouTube Data API v3 for educational videos and playlists,
        then verify public availability and fetch thumbnails via videos.list / playlists.list.
        """
        try:
            search_query = f"{query} full tutorial" if "tutorial" not in query.lower() else query
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "q": search_query,
                    "type": "video,playlist",
                    "maxResults": 5,
                    "relevanceLanguage": "en",
                    "safeSearch": "strict",
                    "key": self.youtube_api_key,
                },
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []

            items = resp.json().get("items", [])
            video_ids: List[str] = []
            playlist_ids: List[str] = []
            for item in items:
                id_obj = item.get("id", {})
                if id_obj.get("videoId"):
                    video_ids.append(id_obj["videoId"])
                elif id_obj.get("playlistId"):
                    playlist_ids.append(id_obj["playlistId"])

            out: List[CandidateResource] = []

            # Verify videos via videos.list (status + snippet + contentDetails)
            if video_ids:
                vresp = await client.get(
                    "https://www.googleapis.com/youtube/v3/videos",
                    params={
                        "part": "snippet,status,contentDetails",
                        "id": ",".join(video_ids),
                        "key": self.youtube_api_key,
                    },
                    timeout=self.timeout,
                )
                if vresp.status_code == 200:
                    for v in vresp.json().get("items", []):
                        status = v.get("status", {})
                        if status.get("privacyStatus") != "public":
                            continue
                        if status.get("uploadStatus") not in (None, "processed"):
                            continue

                        snippet = v.get("snippet", {})
                        title = html.unescape((snippet.get("title") or "").strip())
                        desc = html.unescape((snippet.get("description") or "").strip())[:240]
                        channel = (snippet.get("channelTitle") or "YouTube").strip()
                        thumbs = snippet.get("thumbnails", {})
                        thumb_url = (
                            thumbs.get("medium", {}).get("url")
                            or thumbs.get("high", {}).get("url")
                            or thumbs.get("default", {}).get("url")
                        )
                        vid = v.get("id")
                        if not vid or not title:
                            continue

                        # Skip Shorts / ultra-short clips if detectable
                        duration = v.get("contentDetails", {}).get("duration", "")
                        if "#shorts" in title.lower():
                            continue

                        is_reputable = channel.lower() in REPUTABLE_YOUTUBE_CHANNELS
                        trust = 10 if is_reputable else 8
                        out.append(
                            CandidateResource(
                                name=title,
                                platform=f"YouTube ({channel})",
                                type="Video",
                                url=f"https://www.youtube.com/watch?v={vid}",
                                skill=skill,
                                description=desc or f"Educational video tutorial on {skill} by {channel}.",
                                thumbnail=thumb_url,
                                trust_score=trust,
                                validation_status="valid",  # Verified via YouTube Data API
                            )
                        )

            # Verify playlists via playlists.list
            if playlist_ids:
                presp = await client.get(
                    "https://www.googleapis.com/youtube/v3/playlists",
                    params={
                        "part": "snippet,status,contentDetails",
                        "id": ",".join(playlist_ids),
                        "key": self.youtube_api_key,
                    },
                    timeout=self.timeout,
                )
                if presp.status_code == 200:
                    for pl in presp.json().get("items", []):
                        status = pl.get("status", {})
                        if status.get("privacyStatus") != "public":
                            continue
                        item_count = pl.get("contentDetails", {}).get("itemCount", 0)
                        if item_count <= 0:
                            continue

                        snippet = pl.get("snippet", {})
                        title = html.unescape((snippet.get("title") or "").strip())
                        desc = html.unescape((snippet.get("description") or "").strip())[:240]
                        channel = (snippet.get("channelTitle") or "YouTube").strip()
                        thumbs = snippet.get("thumbnails", {})
                        thumb_url = (
                            thumbs.get("medium", {}).get("url")
                            or thumbs.get("high", {}).get("url")
                            or thumbs.get("default", {}).get("url")
                        )
                        pid = pl.get("id")
                        if not pid or not title:
                            continue

                        is_reputable = channel.lower() in REPUTABLE_YOUTUBE_CHANNELS
                        trust = 10 if is_reputable else 8
                        out.append(
                            CandidateResource(
                                name=title,
                                platform=f"YouTube ({channel})",
                                type="Playlist",
                                url=f"https://www.youtube.com/playlist?list={pid}",
                                skill=skill,
                                description=desc or f"YouTube learning playlist ({item_count} videos) on {skill}.",
                                thumbnail=thumb_url,
                                trust_score=trust,
                                validation_status="valid",  # Verified via YouTube Data API
                            )
                        )

            return out
        except Exception:
            return []

    async def _search_microsoft_learn(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        """Retrieve official Microsoft Learn modules, learning paths, and documentation."""
        try:
            resp = await client.get(
                "https://learn.microsoft.com/api/search",
                params={"search": skill, "locale": "en-us", "$top": 4},
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            out: List[CandidateResource] = []
            for item in data.get("results", []):
                url = item.get("url", "")
                title = (item.get("title") or "").strip()
                desc = (item.get("description") or "").strip()[:240]
                if not url or not title:
                    continue
                is_training = "/training/modules/" in url or "/training/paths/" in url
                rtype = "Course" if "/training/paths/" in url else "Documentation"
                out.append(
                    CandidateResource(
                        name=title,
                        platform="Microsoft Learn",
                        type=rtype,
                        url=url,
                        skill=skill,
                        description=desc or f"Official Microsoft Learn resource for {skill}.",
                        trust_score=10 if is_training else 9,
                    )
                )
            return out
        except Exception:
            return []

    async def _search_official_package_docs(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        """Discover official documentation URLs dynamically via PyPI and npm registry APIs."""
        lower = skill.strip().lower()
        out: List[CandidateResource] = []

        pypi_pkg = PYPI_PACKAGE_HINTS.get(lower)
        if pypi_pkg:
            try:
                resp = await client.get(
                    f"https://pypi.org/pypi/{pypi_pkg}/json",
                    timeout=self.timeout,
                )
                if resp.status_code == 200:
                    info = resp.json().get("info", {})
                    project_urls = info.get("project_urls") or {}
                    doc_url = (
                        project_urls.get("Documentation")
                        or project_urls.get("Docs")
                        or project_urls.get("Homepage")
                        or info.get("home_page")
                        or ""
                    )
                    summary = (info.get("summary") or "").strip()[:220]
                    if doc_url and is_well_formed_url(doc_url) and not is_generic_homepage(doc_url):
                        platform, _, _ = infer_platform_and_type(doc_url, pypi_pkg)
                        out.append(
                            CandidateResource(
                                name=f"{info.get('name', pypi_pkg)} Official Documentation",
                                platform=platform,
                                type="Documentation",
                                url=doc_url,
                                skill=skill,
                                description=summary or f"Official documentation for {skill}.",
                                trust_score=10,
                            )
                        )
            except Exception:
                pass

        npm_pkg = NPM_PACKAGE_HINTS.get(lower)
        if npm_pkg:
            try:
                resp = await client.get(
                    f"https://registry.npmjs.org/{npm_pkg}",
                    timeout=self.timeout,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    doc_url = data.get("homepage") or ""
                    summary = (data.get("description") or "").strip()[:220]
                    if doc_url and is_well_formed_url(doc_url):
                        platform, _, _ = infer_platform_and_type(doc_url, npm_pkg)
                        out.append(
                            CandidateResource(
                                name=f"{npm_pkg.title()} Official Documentation",
                                platform=platform,
                                type="Documentation",
                                url=doc_url,
                                skill=skill,
                                description=summary or f"Official documentation for {skill}.",
                                trust_score=10,
                            )
                        )
            except Exception:
                pass

        return out

    async def _get_cached_w3schools_urls(self, client: httpx.AsyncClient) -> List[str]:
        now = time.time()
        cached = _CACHE.get("w3schools_sitemap")
        if cached and now - cached[0] < _CACHE_TTL_SECONDS:
            return cached[1]  # type: ignore[return-value]

        try:
            resp = await client.get("https://www.w3schools.com/sitemap.xml", timeout=self.timeout)
            if resp.status_code != 200:
                return []
            root = ET.fromstring(resp.text)
            urls = [
                elem.text.strip()
                for elem in root.iter()
                if elem.tag.endswith("loc") and elem.text
            ]
            _CACHE["w3schools_sitemap"] = (now, urls)
            return urls
        except Exception:
            return []

    async def _search_w3schools_sitemap(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        """Discover W3Schools tutorials dynamically via W3Schools' official sitemap.xml."""
        tokens = _skill_tokens(skill)
        if not tokens:
            return []

        urls = await self._get_cached_w3schools_urls(client)
        if not urls:
            return []

        scored: List[Tuple[int, str]] = []
        for u in urls:
            lower_u = u.lower()
            if not lower_u.endswith(".asp"):
                continue
            score = 0
            for tok in tokens:
                if f"/{tok}/" in lower_u:
                    score += 5
                elif tok in lower_u:
                    score += 2
            if "default.asp" in lower_u or "intro" in lower_u or "getting_started" in lower_u:
                score += 3
            if score >= 4:
                scored.append((score, u))

        scored.sort(key=lambda x: x[0], reverse=True)
        out: List[CandidateResource] = []
        for _, url in scored[:2]:
            slug = urlparse(url).path.strip("/").replace(".asp", "").replace("/", " - ").replace("_", " ").title()
            out.append(
                CandidateResource(
                    name=f"W3Schools: {slug}",
                    platform="W3Schools",
                    type="Tutorial",
                    url=url,
                    skill=skill,
                    description=f"Interactive W3Schools tutorial and examples for {skill}.",
                    trust_score=9,
                )
            )
        return out

    async def _get_cached_freecodecamp_items(self, client: httpx.AsyncClient) -> List[Tuple[str, str, str]]:
        now = time.time()
        cached = _CACHE.get("fcc_rss")
        if cached and now - cached[0] < _CACHE_TTL_SECONDS:
            return cached[1]  # type: ignore[return-value]

        try:
            resp = await client.get("https://www.freecodecamp.org/news/rss/", timeout=self.timeout)
            if resp.status_code != 200:
                return []
            root = ET.fromstring(resp.text)
            items: List[Tuple[str, str, str]] = []
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                desc = re.sub(r"<[^>]+>", "", (item.findtext("description") or "")).strip()[:220]
                if title and link:
                    items.append((title, link, desc))
            _CACHE["fcc_rss"] = (now, items)
            return items
        except Exception:
            return []

    async def _search_freecodecamp_rss(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        """Discover freeCodeCamp tutorials dynamically via freeCodeCamp's public RSS feed."""
        tokens = _skill_tokens(skill)
        if not tokens:
            return []

        items = await self._get_cached_freecodecamp_items(client)
        out: List[CandidateResource] = []
        for title, link, desc in items:
            haystack = f"{title} {desc}".lower()
            if all(tok in haystack for tok in tokens):
                out.append(
                    CandidateResource(
                        name=title,
                        platform="freeCodeCamp",
                        type="Tutorial",
                        url=link,
                        skill=skill,
                        description=desc or f"freeCodeCamp guide on {skill}.",
                        trust_score=9,
                    )
                )
                if len(out) >= 2:
                    break
        return out

    async def _search_tavily(
        self, client: httpx.AsyncClient, skill: str, query: str
    ) -> List[CandidateResource]:
        try:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": self.tavily_api_key,
                    "query": f"{query} free documentation tutorial",
                    "search_depth": "basic",
                    "max_results": 5,
                    "include_domains": TRUSTED_SEARCH_DOMAINS,
                },
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            out: List[CandidateResource] = []
            for item in data.get("results", []):
                url = item.get("url", "")
                title = (item.get("title") or "").strip()
                snippet = (item.get("content") or "").strip()[:240]
                if not url or not title:
                    continue
                platform, rtype, trust = infer_platform_and_type(url, title)
                out.append(
                    CandidateResource(
                        name=title,
                        platform=platform,
                        type=rtype,
                        url=url,
                        skill=skill,
                        description=snippet or f"Free {rtype.lower()} covering {skill}.",
                        trust_score=trust + 1,
                    )
                )
            return out
        except Exception:
            return []

    async def _search_serper(
        self, client: httpx.AsyncClient, skill: str, query: str
    ) -> List[CandidateResource]:
        try:
            resp = await client.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": self.serper_api_key, "Content-Type": "application/json"},
                json={"q": f"{query} tutorial OR documentation free", "num": 5},
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            out: List[CandidateResource] = []
            for item in data.get("organic", []):
                url = item.get("link", "")
                title = (item.get("title") or "").strip()
                snippet = (item.get("snippet") or "").strip()[:240]
                if not url or not title:
                    continue
                platform, rtype, trust = infer_platform_and_type(url, title)
                out.append(
                    CandidateResource(
                        name=title,
                        platform=platform,
                        type=rtype,
                        url=url,
                        skill=skill,
                        description=snippet or f"Free {rtype.lower()} for learning {skill}.",
                        trust_score=trust,
                    )
                )
            return out
        except Exception:
            return []

    async def _search_mdn(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        try:
            resp = await client.get(
                "https://developer.mozilla.org/api/v1/search",
                params={"q": skill, "locale": "en-US"},
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            out: List[CandidateResource] = []
            for doc in data.get("documents", [])[:2]:
                mdn_path = doc.get("mdn_url", "")
                title = (doc.get("title") or "").strip()
                summary = (doc.get("summary") or "").strip()[:220]
                if not mdn_path or not title:
                    continue
                out.append(
                    CandidateResource(
                        name=title,
                        platform="MDN Web Docs",
                        type="Documentation",
                        url=f"https://developer.mozilla.org{mdn_path}",
                        skill=skill,
                        description=summary or f"MDN Web Docs reference and guide for {skill}.",
                        trust_score=10,
                    )
                )
            return out
        except Exception:
            return []

    async def _search_devto(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        try:
            tag = _skill_to_devto_tag(skill)
            if not tag:
                return []
            resp = await client.get(
                "https://dev.to/api/articles",
                params={"tag": tag, "top": 90, "per_page": 2},
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []
            articles = resp.json()
            if not isinstance(articles, list):
                return []
            out: List[CandidateResource] = []
            for art in articles:
                url = art.get("url", "")
                title = (art.get("title") or "").strip()
                desc = (art.get("description") or "").strip()[:220]
                if not url or not title:
                    continue
                out.append(
                    CandidateResource(
                        name=title,
                        platform="DEV Community",
                        type="Tutorial",
                        url=url,
                        skill=skill,
                        description=desc or f"Developer tutorial covering {skill}.",
                        trust_score=6,
                    )
                )
            return out
        except Exception:
            return []

    async def _search_github(
        self, client: httpx.AsyncClient, skill: str
    ) -> List[CandidateResource]:
        try:
            headers = {"Accept": "application/vnd.github+json"}
            if self.github_token:
                headers["Authorization"] = f"Bearer {self.github_token}"
            resp = await client.get(
                "https://api.github.com/search/repositories",
                params={
                    "q": f"{skill} tutorial OR guide OR roadmap in:name,description",
                    "sort": "stars",
                    "order": "desc",
                    "per_page": 2,
                },
                headers=headers,
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            out: List[CandidateResource] = []
            for repo in data.get("items", []):
                url = repo.get("html_url", "")
                name = (repo.get("full_name") or "").strip()
                desc = (repo.get("description") or "").strip()[:220]
                if not url or not name:
                    continue
                out.append(
                    CandidateResource(
                        name=name,
                        platform="GitHub",
                        type="Tutorial",
                        url=url,
                        skill=skill,
                        description=desc or f"Open-source learning repository for {skill}.",
                        trust_score=7,
                    )
                )
            return out
        except Exception:
            return []

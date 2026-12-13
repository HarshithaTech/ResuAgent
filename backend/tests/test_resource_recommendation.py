import io
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.agents.roadmap_planner import RoadmapPlannerAgent
from backend.main import app
from backend.services.resource_retriever import (
    CandidateResource,
    ResourceRetriever,
    canonicalize_url,
    infer_platform_and_type,
)
from backend.services.url_validator import (
    is_generic_homepage,
    is_paid_domain_or_url,
    is_well_formed_url,
    validate_url,
)


def test_url_format_and_filters():
    assert is_well_formed_url("https://docs.python.org/3/tutorial/")
    assert not is_well_formed_url("not-a-url")
    assert not is_well_formed_url("https://example.com/placeholder")
    assert not is_well_formed_url("http://localhost:8000/test")

    assert is_generic_homepage("https://www.youtube.com/")
    assert is_generic_homepage("https://www.freecodecamp.org")
    assert not is_generic_homepage("https://www.freecodecamp.org/learn/scientific-computing-with-python/")

    assert is_paid_domain_or_url("https://www.udemy.com/course/python/")
    assert is_paid_domain_or_url("https://www.codecademy.com/pro/membership")
    assert not is_paid_domain_or_url("https://learn.microsoft.com/en-us/training/paths/beginner-python/")


def test_canonicalize_and_platform_inference():
    u1 = "https://docs.python.org/3/tutorial/?utm_source=google&utm_medium=cpc"
    u2 = "https://docs.python.org/3/tutorial"
    assert canonicalize_url(u1) == canonicalize_url(u2)

    platform, rtype, trust = infer_platform_and_type("https://learn.microsoft.com/en-us/training/python")
    assert platform == "Microsoft Learn"
    assert rtype == "Documentation"
    assert trust >= 9

    platform2, rtype2, _ = infer_platform_and_type("https://www.w3schools.com/python/default.asp")
    assert platform2 == "W3Schools"
    assert rtype2 == "Tutorial"


@pytest.mark.asyncio
async def test_validate_url_handles_200_404_403_and_youtube():
    async def handler(request: httpx.Request) -> httpx.Response:
        url_str = str(request.url)
        if "youtube.com/oembed" in url_str:
            target = request.url.params.get("url", "")
            if "VALID_VID" in target:
                return httpx.Response(200, json={"title": "Python Tutorial", "author_name": "freeCodeCamp"})
            return httpx.Response(404, text="Not Found")
        if "good-docs.org" in url_str:
            return httpx.Response(200, text="<html><title>FastAPI Tutorial</title></html>")
        if "broken-docs.org" in url_str:
            return httpx.Response(404, text="Not Found")
        if "soft404.org" in url_str:
            if request.method == "HEAD":
                return httpx.Response(405)
            return httpx.Response(200, text="<html><title>404 Not Found</title><body>Page not found</body></html>")
        if "cloudflare-protected.org" in url_str:
            return httpx.Response(403, text="Forbidden")
        return httpx.Response(200)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
        res_ok = await validate_url("https://good-docs.org/fastapi/tutorial", client=client)
        assert res_ok.status == "valid"

        res_404 = await validate_url("https://broken-docs.org/missing", client=client)
        assert res_404.status == "invalid"

        res_soft = await validate_url("https://soft404.org/missing-guide", client=client)
        assert res_soft.status == "invalid"

        res_403 = await validate_url("https://cloudflare-protected.org/react-guide", client=client)
        assert res_403.status == "uncertain"
        assert res_403.is_usable

        yt_ok = await validate_url("https://www.youtube.com/watch?v=VALID_VID", client=client)
        assert yt_ok.status == "valid"

        yt_bad = await validate_url("https://www.youtube.com/playlist?list=UNAVAILABLE_LIST", client=client)
        assert yt_bad.status == "invalid"


@pytest.mark.asyncio
async def test_resource_retriever_filters_and_deduplicates():
    retriever = ResourceRetriever()

    async def fake_ms(client, skill):
        return [
            CandidateResource(
                name=f"{skill} on Microsoft Learn",
                platform="Microsoft Learn",
                type="Documentation",
                url=f"https://learn.microsoft.com/en-us/training/{skill.lower().replace(' ', '-')}",
                skill=skill,
                description=f"Official Microsoft Learn module for {skill}.",
                trust_score=10,
            ),
            # Duplicate with utm param
            CandidateResource(
                name=f"{skill} on Microsoft Learn Duplicate",
                platform="Microsoft Learn",
                type="Documentation",
                url=f"https://learn.microsoft.com/en-us/training/{skill.lower().replace(' ', '-')}?utm_source=test",
                skill=skill,
                description="Duplicate link",
                trust_score=8,
            ),
            # Paid resource that must be filtered out
            CandidateResource(
                name=f"Paid {skill} Bootcamp",
                platform="Udemy",
                type="Course",
                url=f"https://www.udemy.com/course/{skill.lower().replace(' ', '-')}/",
                skill=skill,
                description="Paid course",
                trust_score=9,
            ),
            # Generic homepage that must be filtered out
            CandidateResource(
                name="YouTube Home",
                platform="YouTube",
                type="Video",
                url="https://www.youtube.com/",
                skill=skill,
                description="Homepage",
                trust_score=9,
            ),
        ]

    async def fake_empty(client, skill):
        return []

    async def fake_validate(urls, timeout=6.0, max_concurrency=8):
        from backend.services.url_validator import ValidationResult

        return [
            ValidationResult(url=u, final_url=u, status="valid", http_status=200)
            for u in urls
        ]

    with patch.object(retriever, "_search_microsoft_learn", side_effect=fake_ms), \
         patch.object(retriever, "_search_mdn", side_effect=fake_empty), \
         patch.object(retriever, "_search_devto", side_effect=fake_empty), \
         patch.object(retriever, "_search_github", side_effect=fake_empty), \
         patch("backend.services.resource_retriever.validate_urls", side_effect=fake_validate):
        skills = ["Python", "Machine Learning", "Deep Learning", "React", "FastAPI"]
        results = await retriever.retrieve_for_skills(skills, target_role="AI Engineer")

    urls = [r.url for r in results]
    assert len(results) == 5
    assert all("udemy.com" not in u for u in urls)
    assert all(u != "https://www.youtube.com/" for u in urls)
    assert len(set(canonicalize_url(u) for u in urls)) == len(urls)


@pytest.mark.asyncio
async def test_roadmap_planner_rejects_fabricated_urls_and_handles_empty_fallback():
    planner = RoadmapPlannerAgent()
    planner.client = MagicMock()

    jd_response_json = json.dumps({
        "match_score": 68,
        "matched_keywords": ["Python"],
        "missing_keywords": ["FastAPI", "LangChain", "Generative AI"],
        "match_summary": "Strong Python base; needs FastAPI, LangChain, and Generative AI.",
        "weeks": [
            {"week_number": i, "topics": [f"Topic {i}"], "tasks": [f"Task {i}"], "outcome": f"Outcome {i}"}
            for i in range(1, 6)
        ],
    })

    verified_pool = [
        CandidateResource(
            name="FastAPI Official Tutorial",
            platform="FastAPI Official Docs",
            type="Documentation",
            url="https://fastapi.tiangolo.com/tutorial/",
            skill="FastAPI",
            description="Official step-by-step FastAPI tutorial.",
            trust_score=10,
            validation_status="valid",
        ),
        CandidateResource(
            name="LangChain Introduction",
            platform="LangChain Official Docs",
            type="Documentation",
            url="https://python.langchain.com/docs/introduction/",
            skill="LangChain",
            description="Official LangChain introduction and concepts.",
            trust_score=10,
            validation_status="valid",
        ),
    ]

    # LLM tries to sneak in a fabricated URL alongside a valid one
    curation_response_json = json.dumps({
        "resources": [
            {
                "id": 0,
                "name": "FastAPI Official Tutorial",
                "platform": "FastAPI Official Docs",
                "type": "Documentation",
                "skill": "FastAPI",
                "description": "Learn FastAPI fundamentals and API routing.",
                "url": "https://fastapi.tiangolo.com/tutorial/",
            },
            {
                "id": 999,
                "name": "Hallucinated Course",
                "platform": "FakeSite",
                "type": "Course",
                "skill": "Generative AI",
                "description": "Fake",
                "url": "https://fake-hallucinated-url.org/course",
            },
        ]
    })

    planner.client.chat.completions.create = MagicMock(
        side_effect=[
            SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=jd_response_json))]),
            SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=curation_response_json))]),
        ]
    )

    with patch.object(planner.retriever, "retrieve_for_skills", new=AsyncMock(return_value=verified_pool)):
        res = await planner.generate_roadmap_with_jd(
            skills=["Python"],
            target_role="Generative AI Engineer",
            job_description="Looking for Python, FastAPI, LangChain, Generative AI.",
        )

    assert len(res["weeks"]) == 5
    assert res["match_score"] == 68
    # Only the verified resource is returned; hallucinated URL is excluded; no fake filler to reach 5
    assert len(res["top_resources"]) == 1
    assert res["top_resources"][0]["url"] == "https://fastapi.tiangolo.com/tutorial/"
    assert res["top_resources"][0]["platform"] == "FastAPI Official Docs"
    assert res["top_resources"][0]["skill"] == "FastAPI"

    # Now test 0 verified resources -> empty list + graceful message
    planner.client.chat.completions.create = MagicMock(
        return_value=SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=jd_response_json))])
    )
    with patch.object(planner.retriever, "retrieve_for_skills", new=AsyncMock(return_value=[])):
        res_empty = await planner.generate_roadmap_with_jd(
            skills=["Python"],
            target_role="Generative AI Engineer",
            job_description="Looking for Python, FastAPI, LangChain.",
        )
    assert res_empty["top_resources"] == []
    assert res_empty["free_resources"] == []
    assert "No verified live learning resources" in res_empty["resources_message"]


def test_fastapi_endpoints_preserve_existing_functionality():
    client = TestClient(app)

    health = client.get("/")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    sample_resume = "Skills: Python, SQL, Git\nProjects: Portfolio API"
    with patch(
        "backend.routers.resume.parser_agent.parse_resume",
        new=AsyncMock(
            return_value={
                "skills": ["Python", "SQL", "Git"],
                "projects": ["Portfolio API"],
                "raw_text_summary": "Python developer",
            }
        ),
    ):
        upload_res = client.post(
            "/resume/upload",
            files={"file": ("resume.txt", io.BytesIO(sample_resume.encode("utf-8")), "text/plain")},
        )
    assert upload_res.status_code == 200
    assert "skills" in upload_res.json()
    assert "score" in upload_res.json()

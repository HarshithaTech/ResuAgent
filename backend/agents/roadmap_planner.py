import os
import json
from typing import Dict, List
from dotenv import load_dotenv
from groq import Groq

from ..services.resource_retriever import CandidateResource, ResourceRetriever, canonicalize_url

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

ALLOWED_RESOURCE_TYPES = {"Video", "Playlist", "Documentation", "Tutorial", "Course"}


class RoadmapPlannerAgent:
    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
        self.model = GROQ_MODEL
        self.retriever = ResourceRetriever()

    async def generate_roadmap_with_jd(
        self,
        skills: list,
        target_role: str = "Software Engineer",
        job_description: str = "",
        resume_summary: str = "",
    ):
        """
        Analyzes candidate resume skills against a specific Job Description (or target role),
        computes an ATS-style match score, identifies matched & missing keywords,
        generates a 5-week targeted learning roadmap, and retrieves + verifies real free resources.
        """
        safe_jd = (job_description or "").strip()[:40000]
        safe_role = (target_role or "Software Engineer").strip()
        safe_skills = skills if isinstance(skills, list) else [str(skills)]

        print(f"🛑 ANALYZING JD - Role: {safe_role}, Skills count: {len(safe_skills)}, JD length: {len(safe_jd)} chars")

        parsed = await self._analyze_jd_and_roadmap(safe_skills, safe_role, safe_jd, resume_summary)

        # Generate role-aware search queries via Groq, then retrieve & validate real resources
        missing_keywords = parsed.get("missing_keywords", [])
        search_queries = await self._generate_search_queries(missing_keywords, safe_role)
        verified_candidates = await self.retriever.retrieve_for_skills(
            missing_skills=missing_keywords,
            target_role=safe_role,
            search_queries=search_queries,
        )

        curated_resources = await self._curate_resources(
            verified_candidates=verified_candidates,
            missing_keywords=missing_keywords,
            target_role=safe_role,
            limit=5,
        )

        parsed["top_resources"] = curated_resources
        parsed["free_resources"] = curated_resources
        if not curated_resources:
            parsed["resources_message"] = (
                "No verified live learning resources could be retrieved right now. "
                "Please check your internet connection or try again later."
            )
        else:
            parsed["resources_message"] = ""

        return parsed

    async def _generate_search_queries(
        self, missing_keywords: List[str], target_role: str
    ) -> Dict[str, str]:
        """Use Groq LLM to generate concise, role-tailored search queries for missing skills."""
        skills = [s.strip() for s in missing_keywords if s and s.strip()][:5]
        if not skills:
            return {}

        default_queries = {
            s: f"{s} {target_role} tutorial" if target_role else f"{s} tutorial"
            for s in skills
        }
        if not self.client:
            return default_queries

        prompt = f"""
Target Role: "{target_role}"
Missing Skills: {skills}

Generate one concise, effective educational search query (3-6 words) for each missing skill, tailored to the target role.
Focus on tutorials, documentation walkthroughs, and beginner-to-intermediate learning.

Return ONLY valid JSON:
{{
  "queries": {{
    "<skill>": "<search query>"
  }}
}}
"""
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Output strictly valid JSON without markdown fences."},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )
            raw = completion.choices[0].message.content or "{}"
            data = json.loads(raw.strip())
            qmap = data.get("queries", {})
            if isinstance(qmap, dict):
                for s in skills:
                    if isinstance(qmap.get(s), str) and qmap[s].strip():
                        default_queries[s] = qmap[s].strip()
        except Exception as e:
            print(f"⚠️ Search query generation fallback: {e}")

        return default_queries

    async def _analyze_jd_and_roadmap(
        self,
        safe_skills: list,
        safe_role: str,
        safe_jd: str,
        resume_summary: str,
    ) -> dict:
        prompt = f"""
You are an expert AI Career Coach and Applicant Tracking System (ATS) Specialist.

Analyze the candidate's extracted profile against the target Job Description (JD).

Candidate Skills: {safe_skills}
Candidate Summary: {resume_summary}
Target Role: "{safe_role}"

Job Description:
\"\"\"{safe_jd if safe_jd else f"Job Role: {safe_role}. Typical responsibilities include building, testing, and deploying production-grade systems, collaborating with cross-functional teams, and mastering modern frameworks and tooling."}\"\"\"

Task:
1. CALCULATE MATCH SCORE (0-100):
   Evaluate how strongly the candidate's existing skills meet the requirements and technologies in the Job Description. Be realistic and objective.
2. EXTRACT MATCHED KEYWORDS:
   List technical skills, tools, and methodologies that are present in BOTH the resume and the Job Description.
3. EXTRACT MISSING KEYWORDS:
   List the most critical technical skills, tools, frameworks, and requirements mentioned in the Job Description that the candidate does NOT have in their skills list.
4. MATCH SUMMARY:
   Provide a concise 2-3 sentence overview assessing candidate readiness and primary gaps.
5. 5-WEEK ACTIONABLE STUDY ROADMAP:
   Create a week-by-week learning roadmap (weeks 1 to 5) designed specifically to learn and master the MISSING KEYWORDS required for this job.

Return ONLY a valid JSON object matching this exact structure:
{{
    "match_score": 75,
    "matched_keywords": ["Python", "FastAPI"],
    "missing_keywords": ["Docker", "Kubernetes", "Redis", "Kafka"],
    "match_summary": "Candidate has strong foundations in backend development but lacks containerization and event-driven streaming tools required by this role.",
    "weeks": [
        {{
            "week_number": 1,
            "topics": ["Containerization Fundamentals", "Dockerfile Optimization"],
            "tasks": ["Containerize the backend application", "Multi-stage Docker builds"],
            "outcome": "Able to package and run services in containers"
        }},
        {{
            "week_number": 2,
            "topics": ["Kubernetes Basics", "Pod & Service Orchestration"],
            "tasks": ["Deploy local cluster with Minikube", "Write K8s deployment manifests"],
            "outcome": "Orchestrate multi-container applications"
        }},
        {{
            "week_number": 3,
            "topics": ["In-Memory Caching with Redis", "Cache Invalidation Patterns"],
            "tasks": ["Integrate Redis cache for frequent queries", "Implement TTL and session store"],
            "outcome": "Reduce database load and optimize response times"
        }},
        {{
            "week_number": 4,
            "topics": ["Message Queues with Kafka", "Producer-Consumer Pipelines"],
            "tasks": ["Set up Kafka broker", "Build an asynchronous event worker"],
            "outcome": "Event-driven system design competency"
        }},
        {{
            "week_number": 5,
            "topics": ["System Integration & CI/CD", "Portfolio Showcase"],
            "tasks": ["Build end-to-end project integrating Redis and Docker", "Set up GitHub Actions CI pipeline"],
            "outcome": "Production-ready portfolio project tailored for the target role"
        }}
    ]
}}
"""

        try:
            if not self.client:
                raise ValueError("GROQ_API_KEY is not configured")

            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an ATS and career coaching specialist that outputs strictly valid JSON without preamble or markdown fences.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )
            text = completion.choices[0].message.content
            print(f"🤖 GROQ JD RESPONSE: {text[:200]}...")

            if "```json" in text:
                text = text.replace("```json", "").replace("```", "")
            elif "```" in text:
                text = text.replace("```", "")

            parsed = json.loads(text.strip())

            if "match_score" not in parsed:
                parsed["match_score"] = 70
            if "matched_keywords" not in parsed:
                parsed["matched_keywords"] = [s for s in safe_skills if s.lower() in safe_jd.lower()]
            if "missing_keywords" not in parsed or not parsed["missing_keywords"]:
                parsed["missing_keywords"] = ["System Design", "Cloud Infrastructure", "CI/CD"]
            if "weeks" not in parsed or not parsed["weeks"]:
                parsed["weeks"] = self._generate_fallback_weeks(safe_role, parsed["missing_keywords"])

            parsed["roadmap"] = parsed.get("weeks", [])
            return parsed

        except Exception as e:
            import traceback

            error_msg = f"❌ GROQ JD ANALYSIS ERROR: {e}\n{traceback.format_exc()}"
            print(error_msg)
            with open("roadmap_debug.log", "a", encoding="utf-8") as f:
                f.write(f"\n\n--- ERROR ---\n{error_msg}\n")

            print("⚠️ FALLING BACK TO LOCAL DYNAMIC JD ENGINE")
            return self._fallback_jd_analysis(safe_skills, safe_role, safe_jd)

    async def _curate_resources(
        self,
        verified_candidates: List[CandidateResource],
        missing_keywords: List[str],
        target_role: str,
        limit: int = 5,
    ) -> List[Dict]:
        """
        Use Groq LLM to categorize, rank, describe, and sequence ONLY verified retrieved resources.
        Never allows the LLM to invent or alter URLs.
        """
        if not verified_candidates:
            return []

        # Build a balanced pool across platforms and skills so the LLM sees diverse options
        pool: List[CandidateResource] = []
        seen_pool_urls = set()
        platform_counts: Dict[str, int] = {}
        for cand in verified_candidates:
            canon = canonicalize_url(cand.url)
            if canon in seen_pool_urls:
                continue
            pkey = cand.platform.split("(")[0].strip()
            if platform_counts.get(pkey, 0) >= 4:
                continue
            platform_counts[pkey] = platform_counts.get(pkey, 0) + 1
            seen_pool_urls.add(canon)
            pool.append(cand)
            if len(pool) >= 20:
                break

        candidate_by_id: Dict[int, CandidateResource] = {i: c for i, c in enumerate(pool)}
        candidate_by_url: Dict[str, CandidateResource] = {
            canonicalize_url(c.url): c for c in pool
        }

        if self.client:
            try:
                candidates_payload = [
                    {
                        "id": idx,
                        "title": c.name,
                        "platform": c.platform,
                        "type": c.type,
                        "skill": c.skill,
                        "url": c.url,
                        "snippet": c.description,
                    }
                    for idx, c in enumerate(pool)
                ]

                curation_prompt = f"""
You are a Technical Learning Curator for a candidate targeting the role: "{target_role}".
Missing skills to cover: {missing_keywords}

Below is a JSON list of REAL, VERIFIED free learning resources retrieved from YouTube Data API, Microsoft Learn, W3Schools, Official Docs, MDN, freeCodeCamp, and GitHub.
Select up to {limit} of the best, non-duplicate resources ranked by relevance to "{target_role}" and ordered in a logical learning sequence (fundamentals first, then applied/advanced).

CRITICAL RULES:
- You MUST ONLY select from the provided resources using their exact "id" and exact "url".
- NEVER invent, modify, or guess any URL.
- Aim for platform diversity when available (e.g., combine Official Docs/Microsoft Learn, W3Schools/freeCodeCamp, and YouTube Video/Playlist).
- "type" must be one of: "Video", "Playlist", "Documentation", "Tutorial", "Course".
- Write a concise, helpful "description" (1-2 sentences) explaining why this resource is useful for the target role.
- "skill" must name the specific missing skill this resource develops.

Verified Candidates:
{json.dumps(candidates_payload, ensure_ascii=False)}

Return ONLY a valid JSON object with this exact structure:
{{
    "resources": [
        {{
            "id": 0,
            "name": "Resource Title",
            "platform": "Platform Name",
            "type": "Documentation",
            "skill": "Target Skill",
            "description": "Concise 1-2 sentence explanation of why this resource is useful.",
            "url": "https://exact-url-from-candidate"
        }}
    ]
}}
"""
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You curate verified learning resources and output strictly valid JSON. Never fabricate URLs.",
                        },
                        {"role": "user", "content": curation_prompt},
                    ],
                    response_format={"type": "json_object"},
                )
                raw = completion.choices[0].message.content
                if "```json" in raw:
                    raw = raw.replace("```json", "").replace("```", "")
                elif "```" in raw:
                    raw = raw.replace("```", "")

                data = json.loads(raw.strip())
                items = data.get("resources", [])

                curated: List[Dict] = []
                seen_urls = set()
                for item in items:
                    cid = item.get("id")
                    raw_url = (item.get("url") or "").strip()
                    matched = None
                    if isinstance(cid, int) and cid in candidate_by_id:
                        matched = candidate_by_id[cid]
                    elif raw_url and canonicalize_url(raw_url) in candidate_by_url:
                        matched = candidate_by_url[canonicalize_url(raw_url)]

                    if not matched:
                        continue  # Reject any LLM-invented or altered URL

                    canon = canonicalize_url(matched.url)
                    if canon in seen_urls:
                        continue
                    seen_urls.add(canon)

                    rtype = (item.get("type") or matched.type).strip().title()
                    if rtype not in ALLOWED_RESOURCE_TYPES:
                        rtype = matched.type

                    resource_entry = {
                        "name": (item.get("name") or matched.name).strip(),
                        "platform": (item.get("platform") or matched.platform).strip(),
                        "type": rtype,
                        "skill": (item.get("skill") or matched.skill).strip(),
                        "description": (item.get("description") or matched.description).strip(),
                        "url": matched.url,  # Always use exact verified URL
                    }
                    if matched.thumbnail:
                        resource_entry["thumbnail"] = matched.thumbnail
                    curated.append(resource_entry)
                    if len(curated) >= limit:
                        break

                if curated:
                    return curated
            except Exception as e:
                print(f"⚠️ Resource curation LLM fallback: {e}")

        # Deterministic selection from verified candidates if LLM is unavailable
        return self._select_diverse_candidates(verified_candidates, missing_keywords, limit=limit)

    def _select_diverse_candidates(
        self,
        candidates: List[CandidateResource],
        missing_keywords: List[str],
        limit: int = 5,
    ) -> List[Dict]:
        """Select up to `limit` diverse verified resources across missing skills and platforms."""
        selected: List[Dict] = []
        seen_urls = set()
        used_skills = set()

        def _format(cand: CandidateResource) -> Dict:
            entry = {
                "name": cand.name,
                "platform": cand.platform,
                "type": cand.type if cand.type in ALLOWED_RESOURCE_TYPES else "Tutorial",
                "skill": cand.skill,
                "description": cand.description,
                "url": cand.url,
            }
            if cand.thumbnail:
                entry["thumbnail"] = cand.thumbnail
            return entry

        # First pass: one top verified resource per missing skill
        for cand in candidates:
            canon = canonicalize_url(cand.url)
            if canon in seen_urls or cand.skill in used_skills:
                continue
            seen_urls.add(canon)
            used_skills.add(cand.skill)
            selected.append(_format(cand))
            if len(selected) >= limit:
                return selected

        # Second pass: fill remaining slots up to `limit`
        for cand in candidates:
            canon = canonicalize_url(cand.url)
            if canon in seen_urls:
                continue
            seen_urls.add(canon)
            selected.append(_format(cand))
            if len(selected) >= limit:
                break

        return selected

    async def generate_roadmap(self, skills: list, gap_analysis: list, target_role: str = "Software Engineer"):
        """Backward-compatible method for existing callers"""
        jd_text = f"Looking for an experienced {target_role}. Key focus areas: {', '.join(gap_analysis)}."
        return await self.generate_roadmap_with_jd(skills, target_role, jd_text)

    def _fallback_jd_analysis(self, skills: list, target_role: str, job_description: str):
        """Dynamic local analyzer fallback that guarantees the demo never fails"""
        skills_lower = [str(s).lower() for s in skills]
        jd_lower = job_description.lower() if job_description else target_role.lower()

        potential_keywords = [
            "python", "react", "fastapi", "docker", "kubernetes", "sql", "postgresql",
            "mongodb", "redis", "kafka", "aws", "gcp", "azure", "ci/cd", "graphql",
            "typescript", "pytorch", "tensorflow", "langchain", "llamaindex", "rag",
            "microservices", "system design", "git", "rest api", "testing", "tailwind",
            "machine learning", "deep learning", "generative ai",
        ]

        matched = []
        missing = []

        for kw in potential_keywords:
            in_jd = kw in jd_lower or kw in target_role.lower()
            in_skills = any(kw in s for s in skills_lower)
            if in_jd and in_skills:
                matched.append(kw.title())
            elif in_jd and not in_skills:
                missing.append(kw.title())

        if not matched and skills:
            matched = [str(s).title() for s in skills[:4]]
        if not missing:
            missing = ["System Design", "Cloud Architecture", "Docker", "CI/CD Pipeline"]

        total_relevant = len(matched) + len(missing)
        match_score = int((len(matched) / max(total_relevant, 1)) * 100) if total_relevant > 0 else 65
        match_score = max(min(match_score, 95), 35)

        weeks = self._generate_fallback_weeks(target_role, missing)

        return {
            "match_score": match_score,
            "matched_keywords": matched,
            "missing_keywords": missing,
            "match_summary": f"Your profile matches {len(matched)} key requirements for '{target_role}', with {len(missing)} critical missing skill gaps identified.",
            "weeks": weeks,
            "roadmap": weeks,
        }

    def _generate_fallback_weeks(self, target_role: str, missing: list = None):
        return [
            {
                "week_number": 1,
                "topics": ["Foundations & Core Missing Concepts", "Modern Architecture"],
                "tasks": [
                    f"Deep dive into {missing[0] if missing else 'required tools'}",
                    "Set up practical development environment",
                    "Code 3 hands-on mini-challenges",
                ],
                "outcome": "Solidified fundamentals of missing prerequisites",
            },
            {
                "week_number": 2,
                "topics": ["Intermediate Implementation", "Integration Patterns"],
                "tasks": [
                    f"Implement practical features with {missing[1] if missing and len(missing) > 1 else 'frameworks'}",
                    "Handle edge cases and data validation",
                    "Connect with database",
                ],
                "outcome": "Working prototype demonstrating core functionality",
            },
            {
                "week_number": 3,
                "topics": ["Advanced Tooling & Optimization", "Performance"],
                "tasks": [
                    "Optimize query and response latency",
                    "Write unit and integration tests",
                    "Refactor for maintainability",
                ],
                "outcome": "Production-grade code quality and test coverage",
            },
            {
                "week_number": 4,
                "topics": ["DevOps, Containerization & CI/CD", "Cloud Deployment"],
                "tasks": [
                    "Containerize service with Docker",
                    "Set up automated test pipeline",
                    "Deploy to staging cloud service",
                ],
                "outcome": "Deployable cloud-native architecture",
            },
            {
                "week_number": 5,
                "topics": [f"Capstone Project for {target_role}", "Interview Preparation"],
                "tasks": [
                    "Build end-to-end portfolio project bridging all gaps",
                    "Document architecture diagram in README",
                    "Record project walkthrough video",
                ],
                "outcome": "Compelling portfolio artifact ready for job interviews",
            },
        ]

import os
import json
import re
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

class RoadmapPlannerAgent:
    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
        self.model = GROQ_MODEL

    async def generate_roadmap_with_jd(
        self, 
        skills: list, 
        target_role: str = "Software Engineer", 
        job_description: str = "", 
        resume_summary: str = ""
    ):
        """
        Analyzes candidate resume skills against a specific Job Description (or target role),
        computes an ATS-style match score, identifies matched & missing keywords,
        and generates a 5-week targeted learning roadmap with free resources.
        """
        # Clean and safely truncate very large JD to prevent exceeding token limit (Groq supports 128k, 40k chars is well within limit)
        safe_jd = (job_description or "").strip()[:40000]
        safe_role = (target_role or "Software Engineer").strip()
        safe_skills = skills if isinstance(skills, list) else [str(skills)]

        print(f"🛑 ANALYZING JD - Role: {safe_role}, Skills count: {len(safe_skills)}, JD length: {len(safe_jd)} chars")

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
6. TOP 5 FREE RESOURCES:
   Identify 5 high-quality free resources (official docs, courses, YouTube playlists, or tutorials) specifically covering the missing keywords.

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
    ],
    "top_resources": [
        {{
            "name": "Docker Official Documentation",
            "type": "Documentation",
            "url": "https://docs.docker.com/get-started/"
        }},
        {{
            "name": "Kubernetes the Hard Way",
            "type": "Tutorial",
            "url": "https://github.com/kelseyhightower/kubernetes-the-hard-way"
        }},
        {{
            "name": "Redis University",
            "type": "Course",
            "url": "https://university.redis.com/"
        }},
        {{
            "name": "Confluent Kafka Quickstart",
            "type": "Documentation",
            "url": "https://developer.confluent.io/quickstart/kafka-docker/"
        }},
        {{
            "name": "FreeCodeCamp System Design",
            "type": "Video",
            "url": "https://www.freecodecamp.org/"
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
                    {"role": "system", "content": "You are an ATS and career coaching specialist that outputs strictly valid JSON without preamble or markdown fences."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            text = completion.choices[0].message.content
            print(f"🤖 GROQ JD RESPONSE: {text[:200]}...")

            if "```json" in text:
                text = text.replace("```json", "").replace("```", "")
            elif "```" in text:
                text = text.replace("```", "")

            parsed = json.loads(text.strip())
            
            # Ensure required keys exist
            if "match_score" not in parsed:
                parsed["match_score"] = 70
            if "matched_keywords" not in parsed:
                parsed["matched_keywords"] = [s for s in safe_skills if s.lower() in safe_jd.lower()]
            if "missing_keywords" not in parsed:
                parsed["missing_keywords"] = ["System Design", "Cloud Infrastructure", "CI/CD"]
            if "weeks" not in parsed or not parsed["weeks"]:
                parsed["weeks"] = self._generate_fallback_weeks(safe_role)
            if "top_resources" not in parsed or not parsed["top_resources"]:
                parsed["top_resources"] = self._generate_fallback_resources(safe_role)

            parsed["roadmap"] = parsed.get("weeks", [])
            parsed["free_resources"] = parsed.get("top_resources", [])

            return parsed

        except Exception as e:
            import traceback
            error_msg = f"❌ GROQ JD ANALYSIS ERROR: {e}\n{traceback.format_exc()}"
            print(error_msg)
            with open("roadmap_debug.log", "a", encoding="utf-8") as f:
                f.write(f"\n\n--- ERROR ---\n{error_msg}\n")
            
            print("⚠️ FALLING BACK TO LOCAL DYNAMIC JD ENGINE")
            return self._fallback_jd_analysis(safe_skills, safe_role, safe_jd)

    async def generate_roadmap(self, skills: list, gap_analysis: list, target_role: str = "Software Engineer"):
        """Backward-compatible method for existing callers"""
        jd_text = f"Looking for an experienced {target_role}. Key focus areas: {', '.join(gap_analysis)}."
        return await self.generate_roadmap_with_jd(skills, target_role, jd_text)

    def _fallback_jd_analysis(self, skills: list, target_role: str, job_description: str):
        """Dynamic local analyzer fallback that guarantees the demo never fails"""
        skills_lower = [str(s).lower() for s in skills]
        jd_lower = job_description.lower() if job_description else target_role.lower()

        # Keywords common in modern job postings
        potential_keywords = [
            "python", "react", "fastapi", "docker", "kubernetes", "sql", "postgresql", 
            "mongodb", "redis", "kafka", "aws", "gcp", "azure", "ci/cd", "graphql", 
            "typescript", "pytorch", "tensorflow", "langchain", "llamaindex", "rag", 
            "microservices", "system design", "git", "rest api", "testing", "tailwind"
        ]

        # Detect matched & missing from JD text
        matched = []
        missing = []

        for kw in potential_keywords:
            in_jd = kw in jd_lower or kw in target_role.lower()
            in_skills = any(kw in s for s in skills_lower)
            if in_jd and in_skills:
                matched.append(kw.title())
            elif in_jd and not in_skills:
                missing.append(kw.title())

        # If JD was generic, add sensible defaults
        if not matched and skills:
            matched = [str(s).title() for s in skills[:4]]
        if not missing:
            missing = ["System Design", "Cloud Architecture", "Docker", "CI/CD Pipeline"]

        # Calculate a realistic match score
        total_relevant = len(matched) + len(missing)
        match_score = int((len(matched) / max(total_relevant, 1)) * 100) if total_relevant > 0 else 65
        match_score = max(min(match_score, 95), 35) # realistic bounds

        weeks = self._generate_fallback_weeks(target_role, missing)
        resources = self._generate_fallback_resources(target_role)

        return {
            "match_score": match_score,
            "matched_keywords": matched,
            "missing_keywords": missing,
            "match_summary": f"Your profile matches {len(matched)} key requirements for '{target_role}', with {len(missing)} critical missing skill gaps identified.",
            "weeks": weeks,
            "top_resources": resources,
            "roadmap": weeks,
            "free_resources": resources
        }

    def _generate_fallback_weeks(self, target_role: str, missing: list = None):
        missing_str = ", ".join(missing[:3]) if missing else "Core Technologies"
        return [
            {
                "week_number": 1,
                "topics": ["Foundations & Core Missing Concepts", "Modern Architecture"],
                "tasks": [f"Deep dive into {missing[0] if missing else 'required tools'}", "Set up practical development environment", "Code 3 hands-on mini-challenges"],
                "outcome": "Solidified fundamentals of missing prerequisites"
            },
            {
                "week_number": 2,
                "topics": ["Intermediate Implementation", "Integration Patterns"],
                "tasks": [f"Implement practical features with {missing[1] if len(missing) > 1 else 'frameworks'}", "Handle edge cases and data validation", "Connect with database"],
                "outcome": "Working prototype demonstrating core functionality"
            },
            {
                "week_number": 3,
                "topics": ["Advanced Tooling & Optimization", "Performance"],
                "tasks": ["Optimize query and response latency", "Write unit and integration tests", "Refactor for maintainability"],
                "outcome": "Production-grade code quality and test coverage"
            },
            {
                "week_number": 4,
                "topics": ["DevOps, Containerization & CI/CD", "Cloud Deployment"],
                "tasks": ["Containerize service with Docker", "Set up automated test pipeline", "Deploy to staging cloud service"],
                "outcome": "Deployable cloud-native architecture"
            },
            {
                "week_number": 5,
                "topics": [f"Capstone Project for {target_role}", "Interview Preparation"],
                "tasks": ["Build end-to-end portfolio project bridging all gaps", "Document architecture diagram in README", "Record project walkthrough video"],
                "outcome": "Compelling portfolio artifact ready for job interviews"
            }
        ]

    def _generate_fallback_resources(self, target_role: str):
        return [
            {"name": "GeeksforGeeks Tech Roadmap", "type": "Tutorial", "url": "https://www.geeksforgeeks.org/"},
            {"name": "FreeCodeCamp Complete Guides", "type": "Course", "url": "https://www.freecodecamp.org/"},
            {"name": "Official Framework Documentation", "type": "Documentation", "url": "https://devdocs.io/"},
            {"name": "System Design Primer", "type": "Article", "url": "https://github.com/donnemartin/system-design-primer"},
            {"name": "YouTube Tech Project Tutorials", "type": "Video", "url": "https://www.youtube.com/"}
        ]

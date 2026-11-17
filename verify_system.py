import io
from fastapi.testclient import TestClient
from backend.main import app

def run_tests():
    print("==================================================")
    print("   ResuAgent Stateless In-Memory Verification    ")
    print("==================================================")
    
    client = TestClient(app)

    # 1. Health check
    print("\n[1/4] Testing Root Health Check (GET /)...")
    res = client.get("/")
    print(f"Status: {res.status_code}")
    print(f"Response: {res.json()}")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
    print("✅ Health check passed!")

    # 2. Upload Resume (POST /resume/upload)
    print("\n[2/4] Testing Resume Upload (POST /resume/upload)...")
    sample_resume = """
    Harshitha K S
    Full Stack Software Engineer
    Skills: Python, FastAPI, React, JavaScript, Git, REST APIs, Docker, SQL
    Experience: 2 years building web applications and microservices.
    Education: B.Tech in Computer Science and Engineering
    Projects: Career Roadmap Generator with AI, Cloud Analytics Platform
    """
    files = {
        "file": ("harshitha_resume.txt", io.BytesIO(sample_resume.encode("utf-8")), "text/plain")
    }
    upload_res = client.post("/resume/upload", files=files)
    print(f"Status: {upload_res.status_code}")
    upload_data = upload_res.json()
    print(f"Parsed Skills: {upload_data.get('raw_skills')}")
    print(f"Base Score: {upload_data.get('score')}")
    assert upload_res.status_code == 200
    assert "skills" in upload_data
    assert "score" in upload_data
    print("✅ Resume upload passed!")

    # 3. Targeted JD Matching & Roadmap (POST /resume/roadmap)
    print("\n[3/4] Testing JD Alignment & 5-Week Roadmap (POST /resume/roadmap)...")
    sample_jd = """
    Senior Python & AI Engineer
    Responsibilities:
    - Build scalable backend APIs using FastAPI and Python.
    - Design and integrate Large Language Models (LLMs) with Groq and LangChain.
    - Deploy containerized services with Docker and Kubernetes on AWS.
    Required Skills:
    Python, FastAPI, Docker, Kubernetes, AWS, LLM Integration, LangChain, CI/CD, Redis, PostgreSQL.
    """
    roadmap_payload = {
        "target_role": "Senior Python & AI Engineer",
        "job_description": sample_jd,
        "skills": upload_data.get("raw_skills", ["Python", "FastAPI", "React"]),
        "resume_summary": upload_data.get("parsed_summary", "")
    }
    roadmap_res = client.post("/resume/roadmap", json=roadmap_payload)
    print(f"Status: {roadmap_res.status_code}")
    roadmap_data = roadmap_res.json()
    print(f"ATS Match Score: {roadmap_data.get('match_score')}%")
    print(f"Matched Keywords ({len(roadmap_data.get('matched_keywords', []))}): {roadmap_data.get('matched_keywords')}")
    print(f"Missing Keywords ({len(roadmap_data.get('missing_keywords', []))}): {roadmap_data.get('missing_keywords')}")
    print(f"Roadmap Weeks Generated: {len(roadmap_data.get('weeks', []))}")
    print(f"Free Resources Recommended: {len(roadmap_data.get('top_resources', []))}")
    assert roadmap_res.status_code == 200
    assert len(roadmap_data.get("weeks", [])) == 5
    assert len(roadmap_data.get("top_resources", [])) > 0
    print("✅ 5-Week Roadmap & JD Alignment passed!")

    # 4. Admin Dashboard & Leaderboard (GET /admin/dashboard)
    print("\n[4/4] Testing Admin & Leaderboard Analytics (GET /admin/dashboard)...")
    admin_res = client.get("/admin/dashboard")
    print(f"Status: {admin_res.status_code}")
    admin_data = admin_res.json()
    print(f"Leaderboard Entries: {len(admin_data.get('leaderboard', []))}")
    print(f"Skill Stats Entries: {len(admin_data.get('skill_stats', []))}")
    assert admin_res.status_code == 200
    assert len(admin_data["leaderboard"]) > 0
    assert len(admin_data["skill_stats"]) > 0
    print("✅ Admin & Leaderboard analytics passed!")

    print("\n==================================================")
    print("   ALL TESTS PASSED! 100% SUCCESS WITHOUT DB!     ")
    print("==================================================")

if __name__ == "__main__":
    run_tests()

import os
from dotenv import load_dotenv
import json
from groq import Groq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

class ResumeParserAgent:
    def __init__(self):
        self.client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
        self.model = GROQ_MODEL

    async def parse_resume(self, text_content: str):
        if not self.client:
            print("⚠️ RESUME PARSER: GROQ_API_KEY not configured, using mock data")
            return self._fallback_data()

        prompt = f"""
        You are an expert Resume Parser. Analyze the following resume text and extract structured data.
        Return the result as a valid JSON object with the following keys:
        - "skills": list of skills mentioned (e.g. ["Python", "React", "SQL"])
        - "experience_years": estimated years of experience (number)
        - "education": list of degrees (e.g. ["B.Tech Computer Science"])
        - "projects": list of project titles
        - "raw_text_summary": brief summary of the profile

        Resume Text:
        {text_content}
        """

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert Resume Parser that outputs strictly valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            raw_text = completion.choices[0].message.content
            if "```json" in raw_text:
                raw_text = raw_text.replace("```json", "").replace("```", "")
            elif "```" in raw_text:
                raw_text = raw_text.replace("```", "")
            return json.loads(raw_text.strip())
        except Exception as e:
            print(f"Error parsing resume with Groq: {e}")
            print("⚠️ RESUME PARSER FALLBACK: Returning mock data")
            return self._fallback_data()

    def _fallback_data(self):
        return {
            "skills": ["Python", "SQL", "Machine Learning", "Data Analysis", "FastAPI", "React"],
            "experience_years": 2,
            "education": ["B.Tech Computer Science"],
            "projects": ["Agentic Resume Analyzer", "E-commerce Chatbot"],
            "raw_text_summary": "Motivated software engineer with experience in Python full-stack development and AI agents."
        }

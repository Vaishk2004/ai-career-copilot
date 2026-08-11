from openai import OpenAI
import json
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)


def analyze_resume(resume_text, user_goal):

    prompt = f"""
You are a senior software engineer and hiring manager.

Evaluate the resume based on the user's career goal.

User goal:
"{user_goal}"

STRICT RULES:

- Extract only relevant skills for this goal.
- Remove irrelevant skills.
- Identify real missing skills.
- Generate roadmap only for missing skills.
- Generate interview questions relevant to the selected role.
- Make the result different based on the user's goal.

Return ONLY valid JSON.

Required format:

{{
    "skills": [],
    "missing_skills": [],
    "roadmap": [],
    "interview_questions": []
}}

Resume:
{resume_text}
"""

    try:

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            temperature=0.3,
            messages=[
                {
                    "role": "system",
                    "content": "You are a strict hiring manager."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        content = response.choices[0].message.content.strip()

        print("RAW AI RESPONSE:")
        print(content)

        # Remove markdown code fences if present
        if content.startswith("```"):
            content = content.replace("```json", "")
            content = content.replace("```", "")
            content = content.strip()

        result = json.loads(content)

        return result

    except Exception as e:

        print("AI ERROR:", e)

        raise Exception(str(e))
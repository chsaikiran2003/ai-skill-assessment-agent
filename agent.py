import os
import requests
import json
import re
import time
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")

# Verified free models on OpenRouter
MODELS = [
    "openrouter/free",
    "tencent/hy3-preview:free",
    "minimax/minimax-m2.5:free",
]

HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "https://localhost:8501",
    "X-Title": "Catalyst Skill Assessment Agent",
}

def call_llm(messages, temperature=0.7, max_tokens=1500):
    last_error = None
    for model in MODELS:
        for attempt in range(2):  # Reduced back to 2 for speed
            try:
                payload = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                }
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=HEADERS,
                    json=payload,
                    timeout=20,  # Reduced from 60 for speed
                )
                # Show real error details
                if not response.ok:
                    error_body = response.text[:300]
                    last_error = f"{response.status_code} - {error_body}"
                    if response.status_code in (502, 503, 429):
                        time.sleep(1)  # Reduced from 5 to 1 for speed
                        continue
                    else:
                        break  # 400 won't be fixed by retry, try next model
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                if content:
                    return content
            except Exception as e:
                last_error = str(e)
                time.sleep(1)
    raise Exception(f"All models failed. Details: {last_error}")

def extract_skills_from_jd(jd_text):
    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert HR analyst. Extract the key technical and soft skills "
                "required from a Job Description. Return ONLY a valid JSON array of skill strings. "
                "Maximum 8 skills. No explanation, no markdown, just the JSON array.\n"
                'Example: ["Python", "Machine Learning", "SQL", "Communication"]'
            )
        },
        {"role": "user", "content": f"Extract required skills from this JD:\n\n{jd_text}"}
    ]
    raw = call_llm(messages, temperature=0.2, max_tokens=300)
    match = re.search(r'\[.*?\]', raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            pass
    lines = [l.strip().strip('",').strip() for l in raw.strip().split('\n') if l.strip()]
    return [l for l in lines if l and not l.startswith('[') and not l.startswith(']')][:8]

def generate_assessment_question(skill, jd_text, resume_text, conversation_history, question_num):
    system = f"""You are an expert technical interviewer assessing a candidate's proficiency in "{skill}".
Job Description: {jd_text[:600]}
Candidate Resume: {resume_text[:600]}
Ask question #{question_num} (out of 2). Question 1: conceptual. Question 2: practical/scenario.
Ask ONE focused question. Be conversational."""

    messages = [{"role": "system", "content": system}]
    for h in conversation_history:
        messages.append(h)
    messages.append({"role": "user", "content": f"Ask question #{question_num} about {skill}."})
    return call_llm(messages, temperature=0.6)

def score_skill(skill, jd_text, resume_text, qa_pairs):
    qa_text = "\n".join([f"Q: {q}\nA: {a}" for q, a in qa_pairs])
    messages = [
        {
            "role": "system",
            "content": (
                f"You are an expert technical interviewer evaluating a candidate's proficiency in '{skill}'.\n"
                f"JD: {jd_text[:400]}\nResume: {resume_text[:400]}\n\n"
                "Evaluate the Q&A below strictly based on correctness, depth, and relevance to the JD.\n"
                "Return ONLY a valid JSON object (no markdown, no extra text) with this exact structure:\n"
                '{"score": <integer from 1 to 10>, "level": "<Beginner/Intermediate/Advanced/Expert>", "summary": "<brief evaluation>", "gap": "<areas for improvement>"}'
            )
        },
        {"role": "user", "content": f"Q&A:\n{qa_text}"}
    ]
    raw = call_llm(messages, temperature=0.1, max_tokens=400)
    match = re.search(r'\{.*?\}', raw, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except:
            pass
    return {"score": 5, "level": "Intermediate", "summary": raw[:200], "gap": "Unable to fully assess."}

def generate_learning_plan(jd_text, resume_text, skill_scores):
    gaps = [
        f"- {skill}: Score {d.get('score')}/10, Level: {d.get('level')}. Gap: {d.get('gap','')}"
        for skill, d in skill_scores.items() if d.get("score", 10) < 8
    ]
    gaps_text = "\n".join(gaps) if gaps else "Candidate is strong in all assessed skills."
    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert career development coach.\n"
                "Based on the candidate's skill gaps, generate a highly personalized learning plan.\n"
                "You MUST include the following sections:\n"
                "1. Overall Assessment\n"
                "2. Skill Gaps & Adjacent Skills (Focus heavily on adjacent skills the candidate can realistically acquire based on their current resume)\n"
                "3. Curated Resources (Provide specific, high-quality free/trial links or course names)\n"
                "4. Time Estimates & Study Plan (Give realistic hour/week estimates)\n"
                "Use clean markdown formatting."
            )
        },
        {"role": "user", "content": f"JD:\n{jd_text[:500]}\n\nGaps:\n{gaps_text}\n\nGenerate the personalised learning plan."}
    ]
    return call_llm(messages, temperature=0.7, max_tokens=1500)

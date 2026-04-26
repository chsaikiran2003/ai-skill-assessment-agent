import json
from agent import (
    extract_skills_from_jd,
    generate_assessment_question,
    score_skill,
    generate_learning_plan
)

def test_pipeline():
    jd = "We need a Python developer who knows Django and React."
    resume = "I am a frontend dev with 2 years of React experience. I also know a bit of Python."
    
    print("1. Extracting skills...")
    skills = extract_skills_from_jd(jd)
    print("Skills extracted:", skills)
    
    if not skills:
        print("❌ Extraction failed.")
        return

    skill = skills[0]
    print(f"\n2. Generating question for '{skill}'...")
    q1 = generate_assessment_question(skill, jd, resume, [], 1)
    print("Question:", q1)

    print(f"\n3. Scoring skill '{skill}'...")
    qa_pairs = [(q1, "I have built several React components using hooks.")]
    score_data = score_skill(skill, jd, resume, qa_pairs)
    print("Score Data:", json.dumps(score_data, indent=2))

    print("\n4. Generating learning plan...")
    skill_scores = {skill: score_data}
    plan = generate_learning_plan(jd, resume, skill_scores)
    print("Learning Plan:\n", plan[:200], "...\n[TRUNCATED]")

    print("\n✅ All agent functions executed successfully!")

if __name__ == "__main__":
    test_pipeline()

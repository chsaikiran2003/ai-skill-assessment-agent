# Catalyst Hackathon: AI-Powered Skill Assessment Agent

## Overview
This project is an AI-powered agent designed to assess a candidate's true proficiency in the skills required for a specific job. Moving beyond what a resume *claims*, this agent parses a Job Description (JD) and a Resume, extracts the core required skills, and conducts a dynamic, conversational technical interview to evaluate the candidate's real-world knowledge. 

After the assessment, the agent generates a highly personalized learning plan focused on bridging identified gaps, prioritizing **adjacent skills the candidate can realistically acquire**, complete with curated resources and time estimates.

---

## Architecture & Logic Description

The system is built as a highly responsive Streamlit application backed by an advanced LLM routing system (OpenRouter). 

### Scoring & Evaluation Logic
1. **Extraction**: The LLM parses the JD and outputs a strict JSON array of the top 5-8 required technical skills.
2. **Dynamic Q&A**: For each skill, the agent generates two conversational questions. The first question tests conceptual understanding, while the second tests practical/scenario-based application. Context from previous questions in the same skill is retained.
3. **Strict Evaluation**: Once a skill's Q&A is complete, a strict evaluator prompt grades the candidate. To prevent "score anchoring" (a common issue with smaller LLMs lazily assigning a 7/10), the prompt forces the model to evaluate strictly on *correctness, depth, and relevance to the JD*, outputting a robust JSON object containing:
    - Score (1-10)
    - Level (Beginner to Expert)
    - Summary of performance
    - Identified gaps
4. **Learning Plan Generation**: A final synthesis prompt analyzes the gaps and the candidate's existing background (from the resume) to suggest *adjacent* skills they can quickly pick up, avoiding unrealistic recommendations.

### Architecture Diagram
```mermaid
graph TD
    A[Candidate] -->|Uploads Resume| B(Streamlit App)
    A -->|Pastes JD| B
    B -->|Parse & Extract| C{LLM Router - OpenRouter}
    C -->|Extracts Skills| D[Required Skills List]
    D -->|Iterate Skills| E[Dynamic Q&A Chat]
    A -->|Answers Questions| E
    E -->|Context + Answers| C
    C -->|Strict JSON Prompt| F[Scoring & Gap Analysis]
    F -->|All Skills Assessed| G[Learning Plan Generator]
    G --> C
    C -->|Final Output| H[Personalised Learning Plan & Report]
```

## 🔗 Hackathon Submission Links
- **Git Repository**: [https://github.com/chsaikiran2003/ai-skill-assessment-agent](https://github.com/chsaikiran2003/ai-skill-assessment-agent)
- **Demo Video**: [Insert YouTube/Loom Link Here]
- **Live Project Site**: [https://ai-skill-assessment-agent-saajtpl54gplmagrqo4aft.streamlit.app/](https://ai-skill-assessment-agent-saajtpl54gplmagrqo4aft.streamlit.app/)

---

## Local Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/chsaikiran2003/ai-skill-assessment-agent.git
   cd ai-skill-assessment-agent
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Environment Variables**:
   - Create a new file named `.env` in the root directory.
   - Add your OpenRouter API key to the file like this:
     ```
     OPENROUTER_API_KEY="your_api_key_here"
     ```

4. **Run the application**:
   ```bash
   streamlit run app.py
   ```

5. **Usage**:
   - Upload a sample Resume (PDF/TXT/DOCX).
   - Paste a sample Job Description.
   - Click "Start Assessment" and interact with the AI interviewer!

---

## Sample Inputs & Outputs

### Input
**Resume**: A 3-year frontend developer with strong React and basic Python skills.
**Job Description**: Looking for a Full Stack Developer proficient in React, Node.js, and PostgreSQL.

### Output
**Assessment**:
- *React*: 8/10 (Advanced) - Demonstrated strong state management knowledge.
- *Node.js*: 4/10 (Beginner) - Understood basic concepts but struggled with event-loop specifics.
- *PostgreSQL*: 3/10 (Beginner) - Gap in database optimization.

**Personalized Learning Plan**:
- **Adjacent Skills**: Since the candidate knows basic Python and strong JavaScript, shifting from React to Node.js (Express) is highly realistic. 
- **Curated Resources**: Node.js API Design (FreeCodeCamp - 4 hours).
- **Time Estimates**: 2 weeks (10 hrs/week) to bridge the backend gap.

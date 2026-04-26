import streamlit as st
import time
from utils import parse_resume
from agent import (
    extract_skills_from_jd,
    generate_assessment_question,
    score_skill,
    generate_learning_plan,
)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Skill Assessment Agent",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(135deg, #00b09b, #96c93d);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .subtitle { color: #888; font-size: 1rem; margin-bottom: 2rem; }
    .skill-chip {
        display: inline-block;
        background: #1e3a5f;
        color: #7dd3fc;
        border-radius: 20px;
        padding: 4px 14px;
        margin: 4px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .score-box {
        background: #111827;
        border-left: 4px solid #00b09b;
        padding: 12px 16px;
        border-radius: 8px;
        margin: 8px 0;
    }
    .chat-user {
        background: #1e40af22;
        border-radius: 12px 12px 2px 12px;
        padding: 10px 14px;
        margin: 8px 0;
        text-align: right;
    }
    .chat-agent {
        background: #05150a;
        border: 1px solid #1a3a2a;
        border-radius: 2px 12px 12px 12px;
        padding: 10px 14px;
        margin: 8px 0;
    }
    .phase-badge {
        background: #065f46;
        color: #6ee7b7;
        border-radius: 6px;
        padding: 4px 12px;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.05em;
    }
    div[data-testid="stChatMessage"] { border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
defaults = {
    "phase": "setup",          # setup | assessment | results
    "resume_text": "",
    "jd_text": "",
    "required_skills": [],
    "current_skill_idx": 0,
    "current_question_num": 1,
    "current_qa": [],          # [(question, answer), ...]
    "skill_scores": {},        # {skill: {score, level, summary, gap}}
    "chat_history": [],        # [(role, message)]
    "learning_plan": "",
    "pending_question": "",    # question waiting for user reply
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/artificial-intelligence.png", width=64)
    st.markdown("## 🎯 Skill Assessment Agent")
    st.markdown("*Catalyst Hackathon — Deccan AI*")
    st.divider()

    if st.session_state.phase != "setup":
        total = len(st.session_state.required_skills)
        done = len(st.session_state.skill_scores)
        st.markdown("### Progress")
        st.progress(done / total if total else 0)
        st.caption(f"{done} / {total} skills assessed")
        st.divider()
        st.markdown("### Skills")
        for s in st.session_state.required_skills:
            score_data = st.session_state.skill_scores.get(s)
            if score_data:
                sc = score_data["score"]
                color = "#22c55e" if sc >= 7 else "#f59e0b" if sc >= 4 else "#ef4444"
                st.markdown(
                    f'<span style="color:{color}">{"✅" if sc>=7 else "⚠️" if sc>=4 else "❌"} '
                    f'{s} — {sc}/10</span>',
                    unsafe_allow_html=True
                )
            elif s == st.session_state.required_skills[st.session_state.current_skill_idx] if st.session_state.required_skills else False:
                st.markdown(f"🔵 **{s}** ← *assessing*")
            else:
                st.markdown(f"⬜ {s}")

    if st.session_state.phase != "setup":
        st.divider()
        if st.button("🔄 Start Over", use_container_width=True):
            for k, v in defaults.items():
                st.session_state[k] = v
            st.rerun()

# ── Main UI ───────────────────────────────────────────────────────────────────
st.markdown('<div class="main-title">AI Skill Assessment & Learning Plan Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Upload your resume + paste a job description → Get assessed → Get a personalized learning plan</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════
# PHASE 1: SETUP
# ═══════════════════════════════════════════════════════
if st.session_state.phase == "setup":
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📄 Upload Your Resume")
        resume_file = st.file_uploader(
            "Supports PDF, DOCX, TXT",
            type=["pdf", "docx", "txt"],
            label_visibility="collapsed",
            key="resume_uploader"
        )
        if resume_file:
            st.success(f"✅ {resume_file.name} uploaded")

    with col2:
        st.markdown("### 📋 Paste Job Description")
        jd_text = st.text_area(
            "Job Description",
            height=250,
            placeholder="Paste the full job description here...",
            label_visibility="collapsed",
            key="jd_input"
        )

    st.divider()
    col_btn, col_info = st.columns([1, 3])
    with col_btn:
        start_btn = st.button("🚀 Start Assessment", use_container_width=True, type="primary")
    with col_info:
        st.info("The agent will extract required skills from the JD and assess you on each one through a short conversation.")

    if start_btn:
        if not resume_file:
            st.error("Please upload your resume.")
        elif not jd_text.strip():
            st.error("Please paste a job description.")
        else:
            with st.spinner("Parsing resume and extracting skills from JD..."):
                resume_text = parse_resume(resume_file)
                skills = extract_skills_from_jd(jd_text)

            if not skills:
                st.error("Could not extract skills from the JD. Please try a more detailed description.")
            else:
                st.session_state.resume_text = resume_text
                st.session_state.jd_text = jd_text
                st.session_state.required_skills = skills
                st.session_state.phase = "assessment"
                st.rerun()

# ═══════════════════════════════════════════════════════
# PHASE 2: ASSESSMENT (Chat)
# ═══════════════════════════════════════════════════════
elif st.session_state.phase == "assessment":
    skills = st.session_state.required_skills
    idx = st.session_state.current_skill_idx
    current_skill = skills[idx] if idx < len(skills) else None

    # Header
    col_h1, col_h2 = st.columns([3, 1])
    with col_h1:
        if current_skill:
            st.markdown(f"### 💬 Assessing: **{current_skill}**")
    with col_h2:
        st.markdown(
            f'<span class="phase-badge">Skill {idx+1} of {len(skills)}</span>',
            unsafe_allow_html=True
        )

    # Show extracted skills
    if idx == 0 and not st.session_state.chat_history:
        skill_chips = " ".join([f'<span class="skill-chip">{s}</span>' for s in skills])
        st.markdown(f"**Skills identified from JD:** {skill_chips}", unsafe_allow_html=True)
        st.markdown("---")

    # Render chat history
    chat_container = st.container()
    with chat_container:
        for role, msg in st.session_state.chat_history:
            if role == "agent":
                with st.chat_message("assistant", avatar="🤖"):
                    st.markdown(msg)
            else:
                with st.chat_message("user", avatar="👤"):
                    st.markdown(msg)

    # Generate first question for current skill if no pending question
    if not st.session_state.pending_question and current_skill:
        q_num = st.session_state.current_question_num
        with st.spinner(f"Preparing question {q_num} about {current_skill}..."):
            # Build conversation context for this skill
            skill_intro = f"**Starting assessment for: {current_skill}** (Question {q_num}/2)"
            conv_history = []
            for q, a in st.session_state.current_qa:
                conv_history.append({"role": "assistant", "content": q})
                conv_history.append({"role": "user", "content": a})
            question = generate_assessment_question(
                current_skill,
                st.session_state.jd_text,
                st.session_state.resume_text,
                conv_history,
                q_num
            )
        if q_num == 1:
            intro_msg = f"🎯 **Now assessing: {current_skill}**\n\nI'll ask you 2 questions to gauge your proficiency."
            st.session_state.chat_history.append(("agent", intro_msg))
        st.session_state.chat_history.append(("agent", question))
        st.session_state.pending_question = question
        st.rerun()

    # User input
    user_input = st.chat_input(f"Your answer about {current_skill}..." if current_skill else "Type here...")

    if user_input and current_skill:
        st.session_state.chat_history.append(("user", user_input))
        st.session_state.current_qa.append((st.session_state.pending_question, user_input))
        st.session_state.pending_question = ""

        if st.session_state.current_question_num < 2:
            # Ask second question
            st.session_state.current_question_num = 2
        else:
            # Score this skill
            with st.spinner(f"Evaluating your {current_skill} proficiency..."):
                score_data = score_skill(
                    current_skill,
                    st.session_state.jd_text,
                    st.session_state.resume_text,
                    st.session_state.current_qa
                )
            st.session_state.skill_scores[current_skill] = score_data
            sc = score_data.get("score", 5)
            level = score_data.get("level", "Intermediate")
            summary = score_data.get("summary", "")
            color_emoji = "🟢" if sc >= 7 else "🟡" if sc >= 4 else "🔴"
            feedback = (
                f"{color_emoji} **{current_skill} Assessment Complete**\n\n"
                f"**Score:** {sc}/10 | **Level:** {level}\n\n"
                f"{summary}"
            )
            st.session_state.chat_history.append(("agent", feedback))

            # Move to next skill
            next_idx = idx + 1
            st.session_state.current_skill_idx = next_idx
            st.session_state.current_question_num = 1
            st.session_state.current_qa = []

            if next_idx >= len(skills):
                # All done → move to results
                with st.spinner("Generating your personalized learning plan..."):
                    plan = generate_learning_plan(
                        st.session_state.jd_text,
                        st.session_state.resume_text,
                        st.session_state.skill_scores
                    )
                st.session_state.learning_plan = plan
                st.session_state.phase = "results"

        st.rerun()

# ═══════════════════════════════════════════════════════
# PHASE 3: RESULTS
# ═══════════════════════════════════════════════════════
elif st.session_state.phase == "results":
    st.markdown("## 🎉 Assessment Complete!")
    st.markdown("---")

    # Score summary
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown("### 📊 Skill Scores")
        for skill, data in st.session_state.skill_scores.items():
            sc = data.get("score", 5)
            level = data.get("level", "")
            color = "#22c55e" if sc >= 7 else "#f59e0b" if sc >= 4 else "#ef4444"
            bar = "█" * sc + "░" * (10 - sc)
            st.markdown(
                f'<div class="score-box">'
                f'<b style="color:{color}">{skill}</b><br>'
                f'<span style="font-family:monospace;color:{color}">{bar}</span> '
                f'<b>{sc}/10</b> — {level}'
                f'</div>',
                unsafe_allow_html=True
            )

        # Overall score
        scores = [d.get("score", 5) for d in st.session_state.skill_scores.values()]
        avg = sum(scores) / len(scores) if scores else 0
        st.metric("Overall Readiness", f"{avg:.1f} / 10")

    with col2:
        st.markdown("### 📚 Your Personalized Learning Plan")
        st.markdown(st.session_state.learning_plan)

    st.divider()

    # Download buttons
    col_d1, col_d2, col_d3 = st.columns(3)

    # Build report text
    report_lines = ["# AI Skill Assessment Report\n"]
    report_lines.append("## Skill Scores\n")
    for skill, data in st.session_state.skill_scores.items():
        report_lines.append(f"### {skill}")
        report_lines.append(f"- Score: {data.get('score')}/10")
        report_lines.append(f"- Level: {data.get('level')}")
        report_lines.append(f"- Summary: {data.get('summary')}")
        report_lines.append(f"- Gap: {data.get('gap')}\n")
    report_lines.append("## Learning Plan\n")
    report_lines.append(st.session_state.learning_plan)
    report_text = "\n".join(report_lines)

    with col_d1:
        st.download_button(
            "⬇️ Download Full Report",
            data=report_text,
            file_name="skill_assessment_report.md",
            mime="text/markdown",
            use_container_width=True,
            type="primary"
        )
    with col_d2:
        if st.button("🔄 New Assessment", use_container_width=True):
            for k, v in defaults.items():
                st.session_state[k] = v
            st.rerun()
    with col_d3:
        st.info("Share your report with employers!")

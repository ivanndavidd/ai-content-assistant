"""
Optional Streamlit demo for the AI Content Assistant.

Run:  streamlit run app.py

This is a thin demo layer over the same pipeline used by the CLI — it is
NOT a production UI (the test case explicitly excludes building a full UI).
"""
import os
import streamlit as st

import config

st.set_page_config(page_title="AI Content Assistant", layout="wide")
st.title("🧠 AI Content Assistant")
st.caption("Knowledge Base (RAG) · Self-Evaluation · Improvement Loop · "
           "Web Research · Image Prompt")

with st.sidebar:
    st.header("Settings")

    # --- Knowledge base picker (no more editing config.py!) ---------------
    kb_files = config.list_kb_files()
    if not kb_files:
        st.error("No PDF found in the data/ folder. Add a .pdf there.")
        st.stop()
    kb_choice = st.selectbox(
        "Knowledge base (document)",
        kb_files,
        format_func=lambda p: p.name,
        help="Pick any PDF in the data/ folder. Each is indexed separately.")

    st.divider()
    provider = st.selectbox("LLM provider",
                            ["mock", "gemini", "groq", "claude", "ollama"],
                            index=0,
                            help="mock runs offline with no API key")
    os.environ["LLM_PROVIDER"] = provider
    config.LLM_PROVIDER = provider

    st.divider()

    # --- Auto-fill Topic/Audience/Tone to match the chosen document --------
    def _apply_profile(path):
        from src.kb_profile import suggest_profile
        p = suggest_profile(path)
        st.session_state.update(topic=p.topic, audience=p.audience,
                                content_type=p.content_type, tone=p.tone,
                                language=p.language)

    # When the selected document changes, auto-suggest a matching brief.
    if st.session_state.get("_last_kb") != str(kb_choice):
        st.session_state["_last_kb"] = str(kb_choice)
        if "topic" not in st.session_state:
            # first load: seed from config defaults
            st.session_state.update(
                topic=config.DEFAULT_REQUEST.topic,
                audience=config.DEFAULT_REQUEST.audience,
                content_type=config.DEFAULT_REQUEST.content_type,
                tone=config.DEFAULT_REQUEST.tone,
                language=getattr(config.DEFAULT_REQUEST, "language", "English"))
        else:
            with st.spinner(f"Reading '{kb_choice.name}' to suggest a brief…"):
                try:
                    _apply_profile(kb_choice)
                except Exception as e:  # noqa: BLE001
                    st.warning(f"Could not auto-suggest from KB ({e}).")

    if st.button("🔄 Auto-suggest from this document"):
        with st.spinner("Analysing document…"):
            _apply_profile(kb_choice)

    topic = st.text_input("Topic", key="topic")
    audience = st.text_input("Audience", key="audience")
    content_type = st.text_input("Content type", key="content_type")
    tone = st.text_input("Tone", key="tone")
    language = st.text_input("Output language", key="language")
    reingest = st.checkbox("Rebuild index for this document", value=False,
                           help="Tick if you replaced the PDF file contents.")
    run_btn = st.button("Run pipeline", type="primary")

if run_btn:
    request = config.ContentRequest(topic=topic, audience=audience,
                                    content_type=content_type, tone=tone,
                                    language=language)
    with st.spinner(f"Running pipeline on '{kb_choice.name}' (ingest → ideas → "
                    "draft → evaluate → improve → research → image)…"):
        from src.pipeline import run
        result = run(request, force_reingest=reingest, kb_path=kb_choice)

    m = result.meta
    st.success(f"Done · KB `{kb_choice.name}` · provider `{m['llm_provider']}` "
               f"· RAG `{m['rag_backend']}` · {m['chunks']} chunks")

    if result.clarifying_questions:
        st.warning("Clarifying questions the assistant would ask:\n\n" +
                   "\n".join(f"- {q}" for q in result.clarifying_questions))

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("💡 Content ideas")
        for i, idea in enumerate(result.ideas, 1):
            st.markdown(f"**{i}. {idea.get('title')}** — {idea.get('angle')}")
        st.info(f"**Selected:** {result.selected_idea.get('title')}")
    with c2:
        st.subheader("📊 Evaluation")
        st.metric("Initial avg", result.initial_evaluation.average)
        st.metric("Final avg", result.final_evaluation.average)
        st.json(result.final_evaluation.scores)

    st.subheader("🔁 Improvement loop")
    for it in result.improvement.history:
        line = f"Iteration {it.n}: avg **{it.evaluation.average}**"
        if it.stopped_reason:
            line += f" — _{it.stopped_reason}_"
        st.markdown(line)

    st.subheader("🌐 Web research notes")
    st.markdown(result.web_notes or "_none_")

    st.subheader("📄 Final content")
    st.markdown(result.final_content)

    st.subheader("🖼️ Image prompt")
    st.code(result.image_prompt, language="text")
else:
    st.info("Set inputs in the sidebar and click **Run pipeline**. "
            "Default = the test-case scenario (AI in software testing).")

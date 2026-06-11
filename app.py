import streamlit as st
import tempfile
import os
from pathlib import Path

# ── page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="PYQ Intelligence",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── minimal dark CSS ───────────────────────────────────────────────────────────
st.markdown(
    """
<style>
/* base */
html, body, [data-testid="stAppViewContainer"] {
    background: #0d0d0d;
    color: #e8e8e8;
    font-family: 'Inter', sans-serif;
}
[data-testid="stSidebar"] {
    background: #111111;
    border-right: 1px solid #222;
}
/* headings */
h1 { font-size: 1.4rem; font-weight: 600; letter-spacing: -0.02em; color: #fff; }
h2 { font-size: 1.1rem; font-weight: 500; color: #ccc; }
h3 { font-size: 0.95rem; font-weight: 500; color: #aaa; }
/* cards */
.q-card {
    background: #161616;
    border: 1px solid #252525;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 10px;
}
.q-card p { margin: 0 0 6px 0; font-size: 0.9rem; line-height: 1.5; color: #e0e0e0; }
.q-meta { font-size: 0.75rem; color: #666; }
.tag {
    display: inline-block;
    background: #1e1e1e;
    border: 1px solid #333;
    border-radius: 4px;
    padding: 2px 7px;
    font-size: 0.7rem;
    margin-right: 4px;
    color: #999;
}
.accent { color: #e05c5c; }
.bar-wrap { margin: 6px 0; }
.bar-label { font-size: 0.78rem; color: #bbb; width: 180px; display: inline-block; }
.bar-bg { display: inline-block; background: #222; border-radius: 3px; width: 220px; vertical-align: middle; }
.bar-fill { height: 10px; border-radius: 3px; background: #e05c5c; }
.bar-count { font-size: 0.75rem; color: #666; margin-left: 8px; }
/* inputs */
[data-testid="stTextInput"] input,
[data-testid="stSelectbox"] div {
    background: #161616 !important;
    border: 1px solid #2a2a2a !important;
    color: #e0e0e0 !important;
    border-radius: 6px !important;
}
/* buttons */
[data-testid="baseButton-primary"] {
    background: #e05c5c !important;
    border: none !important;
    border-radius: 6px !important;
    color: #fff !important;
    font-size: 0.85rem !important;
}
[data-testid="baseButton-secondary"] {
    background: #1a1a1a !important;
    border: 1px solid #2a2a2a !important;
    color: #ccc !important;
    border-radius: 6px !important;
    font-size: 0.85rem !important;
}
/* tabs */
[data-testid="stTabs"] button {
    color: #666 !important;
    font-size: 0.85rem !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: #e0e0e0 !important;
    border-bottom: 2px solid #e05c5c !important;
}
/* file uploader */
[data-testid="stFileUploader"] {
    background: #111 !important;
    border: 1px dashed #2a2a2a !important;
    border-radius: 8px !important;
}
/* metrics */
[data-testid="stMetric"] { background: #161616; border-radius: 8px; padding: 12px; border: 1px solid #222; }
[data-testid="stMetricValue"] { color: #e05c5c !important; font-size: 1.6rem !important; }
[data-testid="stMetricLabel"] { color: #888 !important; font-size: 0.75rem !important; }
/* divider */
hr { border-color: #222; }
/* expander */
[data-testid="stExpander"] { background: #161616; border: 1px solid #222; border-radius: 8px; }
/* scrollbar */
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: #111; }
::-webkit-scrollbar-thumb { background: #333; border-radius: 2px; }
</style>
""",
    unsafe_allow_html=True,
)

# ── lazy import processor ──────────────────────────────────────────────────────
from utils.processor import (
    process_and_index_pdf,
    semantic_search,
    get_filter_options,
    get_topic_frequency,
    get_all_questions,
    generate_practice_questions,
    reset_collection,
    get_collection,
)

# ── sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📚 PYQ Intelligence")
    st.markdown("<hr>", unsafe_allow_html=True)

    groq_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### Upload PYQs")

    uploaded_files = st.file_uploader(
        "PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    process_btn = st.button("Process PDFs", use_container_width=True, type="primary")

    if process_btn:
        if not groq_key:
            st.error("Enter your Groq API key first.")
        elif not uploaded_files:
            st.warning("Upload at least one PDF.")
        else:
            total = 0
            for uf in uploaded_files:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uf.read())
                    tmp_path = tmp.name
                with st.spinner(f"Processing {uf.name}…"):
                    try:
                        result = process_and_index_pdf(tmp_path, groq_key)
                        total += result["questions_indexed"]
                        st.success(
                            f"✓ {uf.name}\n{result['subject']} · {result['exam_type']} · {result['year']}\n{result['questions_indexed']} questions"
                        )
                    except Exception as e:
                        st.error(f"Error: {e}")
                    finally:
                        os.unlink(tmp_path)
            if total:
                st.balloons()

    st.markdown("<br>", unsafe_allow_html=True)

    try:
        count = get_collection().count()
    except Exception:
        count = 0

    col1, col2 = st.columns(2)
    col1.metric("Indexed", count)

    if st.button("🗑 Reset All", use_container_width=True):
        reset_collection()
        st.rerun()

# ── main ───────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["  Question Bank  ", "  Exam Predictor  ", "  Practice Mode  "])

# ════════════════════════════════════════════════════════════════════════════════
# TAB 1 — QUESTION BANK
# ════════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("#### Question Bank")

    try:
        opts = get_filter_options()
    except Exception:
        opts = {"subjects": [], "years": [], "exam_types": []}

    c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
    query = c1.text_input("Search", placeholder="e.g. explain TCP three-way handshake", label_visibility="collapsed")
    top_k = c2.selectbox("Results", [5, 10, 20, 50], index=1, label_visibility="collapsed")
    subj_filter = c3.selectbox("Subject", ["All"] + opts["subjects"], label_visibility="collapsed")
    exam_filter = c4.selectbox("Exam Type", ["All"] + opts["exam_types"], label_visibility="collapsed")

    yr_col, _, search_col = st.columns([2, 5, 1])
    year_filter = yr_col.selectbox("Year", ["All"] + opts["years"], label_visibility="collapsed")

    filters = {}
    if subj_filter != "All":
        filters["subject"] = subj_filter
    if exam_filter != "All":
        filters["exam_type"] = exam_filter
    if year_filter != "All":
        filters["year"] = year_filter

    if query or filters:
        search_q = query if query else "question"
        with st.spinner("Searching…"):
            results = semantic_search(search_q, filters, top_k)

        if results:
            st.markdown(f"<p style='color:#666;font-size:0.8rem;'>{len(results)} result(s)</p>", unsafe_allow_html=True)
            for r in results:
                m = r["metadata"]
                tags = " ".join(
                    f'<span class="tag">{v}</span>'
                    for v in [m.get("subject"), m.get("exam_type"), m.get("year")]
                    if v and v != "Unknown"
                )
                st.markdown(
                    f"""<div class="q-card">
  <p>{r['question']}</p>
  <div class="q-meta">{tags}
    <span class="tag" style="border-color:#2a2a2a;">score {r['score']:.2f}</span>
  </div>
</div>""",
                    unsafe_allow_html=True,
                )
        else:
            st.markdown("<p style='color:#555;margin-top:40px;text-align:center;'>No results found.</p>", unsafe_allow_html=True)
    else:
        st.markdown("<p style='color:#444;margin-top:60px;text-align:center;'>Enter a search query or apply filters above.</p>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# TAB 2 — EXAM PREDICTOR
# ════════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("#### Exam Predictor")

    try:
        all_qs = get_all_questions()
        freq = get_topic_frequency()
        opts2 = get_filter_options()
    except Exception:
        all_qs, freq, opts2 = [], {}, {"subjects": [], "years": [], "exam_types": []}

    if not all_qs:
        st.markdown("<p style='color:#444;margin-top:60px;text-align:center;'>Process some PDFs first to see predictions.</p>", unsafe_allow_html=True)
    else:
        pred_subj = st.selectbox("Filter by Subject", ["All"] + opts2["subjects"], key="pred_subj")

        # filter freq by subject
        if pred_subj != "All":
            filtered_qs = [q for q in all_qs if q["metadata"].get("subject") == pred_subj]
            local_freq: dict = {}
            for q in filtered_qs:
                for t in q["metadata"].get("topics", "").split(", "):
                    t = t.strip()
                    if t:
                        local_freq[t] = local_freq.get(t, 0) + 1
            local_freq = dict(sorted(local_freq.items(), key=lambda x: x[1], reverse=True))
        else:
            local_freq = freq

        if not local_freq:
            st.info("No topic data available for this subject.")
        else:
            max_count = max(local_freq.values())

            st.markdown("##### Topic Frequency")
            bars_html = ""
            for topic, count in list(local_freq.items())[:20]:
                pct = int((count / max_count) * 220)
                bars_html += f"""
<div class="bar-wrap">
  <span class="bar-label">{topic[:28]}</span>
  <span class="bar-bg"><span class="bar-fill" style="width:{pct}px;display:block;"></span></span>
  <span class="bar-count">{count}</span>
</div>"""
            st.markdown(bars_html, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("##### Likely Topics for Next Exam")

            # simple prediction: topics with high frequency get high stars
            sorted_topics = list(local_freq.items())
            stars_map = {}
            n = len(sorted_topics)
            for i, (t, c) in enumerate(sorted_topics):
                rank = n - i  # highest count = highest rank
                stars = min(5, max(1, round(rank / n * 5 + 0.5)))
                stars_map[t] = (stars, c)

            pred_html = ""
            for topic, (stars, cnt) in list(stars_map.items())[:10]:
                star_str = "★" * stars + "☆" * (5 - stars)
                pred_html += f"""<div class="q-card" style="padding:10px 14px;">
  <span style="color:#e0e0e0;font-size:0.88rem;">{topic}</span>
  <span style="color:#e05c5c;margin-left:12px;font-size:0.85rem;">{star_str}</span>
  <span style="color:#555;font-size:0.75rem;margin-left:8px;">appeared {cnt}×</span>
</div>"""
            st.markdown(pred_html, unsafe_allow_html=True)

            # year-wise breakdown
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("##### Year-wise Stats")

            year_data: dict = {}
            src_qs = [q for q in all_qs if pred_subj == "All" or q["metadata"].get("subject") == pred_subj]
            for q in src_qs:
                yr = q["metadata"].get("year", "Unknown")
                year_data[yr] = year_data.get(yr, 0) + 1

            cols = st.columns(min(len(year_data), 5))
            for i, (yr, cnt) in enumerate(sorted(year_data.items())):
                cols[i % len(cols)].metric(yr, cnt)

# ════════════════════════════════════════════════════════════════════════════════
# TAB 3 — PRACTICE MODE
# ════════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("#### Practice Mode")

    try:
        opts3 = get_filter_options()
    except Exception:
        opts3 = {"subjects": [], "years": [], "exam_types": []}

    p1, p2, p3 = st.columns(3)
    prac_subj = p1.selectbox("Subject", ["All"] + opts3["subjects"], key="prac_subj")
    prac_exam = p2.selectbox("Exam Type", ["All"] + opts3["exam_types"], key="prac_exam")
    prac_num = p3.selectbox("No. of Questions", [5, 10, 15, 20], index=1, key="prac_num")

    mode = st.radio("Mode", ["From PYQs", "AI Generated"], horizontal=True, label_visibility="collapsed")

    gen_btn = st.button("Generate Practice Set", type="primary")

    if gen_btn:
        if mode == "AI Generated" and not groq_key:
            st.error("Enter your Groq API key in the sidebar for AI generation.")
        else:
            try:
                all_qs = get_all_questions()
            except Exception:
                all_qs = []

            if not all_qs:
                st.warning("No questions indexed yet. Upload and process PDFs first.")
            else:
                if mode == "From PYQs":
                    filtered = [
                        q for q in all_qs
                        if (prac_subj == "All" or q["metadata"].get("subject") == prac_subj)
                        and (prac_exam == "All" or q["metadata"].get("exam_type") == prac_exam)
                    ]
                    import random
                    sample = random.sample(filtered, min(prac_num, len(filtered)))

                    if not sample:
                        st.info("No questions match the selected filters.")
                    else:
                        st.markdown(f"<p style='color:#666;font-size:0.8rem;'>{len(sample)} question(s) from PYQs</p>", unsafe_allow_html=True)
                        for i, q in enumerate(sample, 1):
                            m = q["metadata"]
                            tags = " ".join(
                                f'<span class="tag">{v}</span>'
                                for v in [m.get("subject"), m.get("exam_type"), m.get("year")]
                                if v and v != "Unknown"
                            )
                            st.markdown(
                                f"""<div class="q-card">
  <p><span style="color:#e05c5c;font-size:0.8rem;">Q{i}</span>&nbsp; {q['question']}</p>
  <div class="q-meta">{tags}</div>
</div>""",
                                unsafe_allow_html=True,
                            )
                else:
                    with st.spinner("Generating questions with LLM…"):
                        try:
                            qs = generate_practice_questions(prac_subj, prac_exam, prac_num, groq_key)
                            if not qs:
                                st.error("Could not generate questions. Try again.")
                            else:
                                st.markdown(f"<p style='color:#666;font-size:0.8rem;'>{len(qs)} AI-generated question(s)</p>", unsafe_allow_html=True)
                                for i, q in enumerate(qs, 1):
                                    st.markdown(
                                        f"""<div class="q-card">
  <p><span style="color:#e05c5c;font-size:0.8rem;">Q{i}</span>&nbsp; {q}</p>
  <div class="q-meta"><span class="tag">AI Generated</span><span class="tag">{prac_subj}</span><span class="tag">{prac_exam}</span></div>
</div>""",
                                        unsafe_allow_html=True,
                                    )
                        except Exception as e:
                            st.error(f"Error: {e}")

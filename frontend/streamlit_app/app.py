import os, json, io, csv
import requests
import streamlit as st
from components import load_css, verdict_pill, list_missing, score_donut, status_dot

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Resume Relevance Dashboard", layout="wide")
load_css()

# Simple header (no logo)
st.title("Automated Resume Relevance Check")
st.caption("Hybrid (Hard + Soft + LLM)")

# Sidebar: status + dev controls
with st.sidebar:
    st.subheader("Status")
    try:
        _ = requests.get(f"{API_URL}/health", timeout=3)
        st.markdown(status_dot("green") + " Backend: OK", unsafe_allow_html=True)
    except Exception:
        st.markdown(status_dot("red") + " Backend: Offline", unsafe_allow_html=True)
    # LLM status probe via weights (proxy to see API is up)
    try:
        _ = requests.get(f"{API_URL}/api/scoring/weights", timeout=3)
        st.markdown(status_dot("green") + " LLM: Enabled (if key set)", unsafe_allow_html=True)
    except Exception:
        st.markdown(status_dot("amber") + " LLM: Uncertain", unsafe_allow_html=True)

    st.markdown("---")
    # Developer options toggle
    if "show_dev" not in st.session_state:
        st.session_state["show_dev"] = False
    if st.button("Developer Options" if not st.session_state["show_dev"] else "Hide Developer Options"):
        st.session_state["show_dev"] = not st.session_state["show_dev"]

    if st.session_state["show_dev"]:
        st.subheader("Current Config")
        try:
            w = requests.get(f"{API_URL}/api/scoring/weights", timeout=3).json()
            st.write({k: round(float(v), 3) for k, v in w.items()})
        except Exception:
            st.write("Weights unavailable")

        st.markdown("---")
        st.subheader("Dev Controls")
        st.caption("Higher LLM = more accurate but slower. LLM weight cannot go below 0.75.")
        try:
            w = requests.get(f"{API_URL}/api/scoring/weights").json()
        except Exception:
            w = {"llm": 0.75, "hard": 0.12, "good": 0.02, "edu": 0.01, "tfidf": 0.03, "bm25": 0.02, "embed": 0.05}
        llm = st.slider("LLM weight", 0.75, 1.0, float(max(0.75, w.get("llm", 0.75))), 0.01)
        hard = st.slider("Hard match weight", 0.0, 1.0, float(w.get("hard", 0.12)), 0.01)
        embed = st.slider("Embeddings weight", 0.0, 1.0, float(w.get("embed", 0.05)), 0.01)
        tfidf = st.slider("TF-IDF weight", 0.0, 1.0, float(w.get("tfidf", 0.03)), 0.01)
        bm25 = st.slider("BM25 weight", 0.0, 1.0, float(w.get("bm25", 0.02)), 0.01)
        good = st.slider("Good-to-have weight", 0.0, 1.0, float(w.get("good", 0.02)), 0.01)
        edu = st.slider("Education weight", 0.0, 1.0, float(w.get("edu", 0.01)), 0.01)
        cols_dc = st.columns(2)
        with cols_dc[0]:
            if st.button("Apply Weights"):
                new_w = {"llm": llm, "hard": hard, "embed": embed, "tfidf": tfidf, "bm25": bm25, "good": good, "edu": edu}
                r = requests.post(f"{API_URL}/api/scoring/weights", json=new_w)
                if r.ok:
                    st.success("Weights applied. Re-run to see effect.")
                else:
                    st.error(r.text)
        with cols_dc[1]:
            if st.button("Reset to Defaults"):
                r = requests.post(f"{API_URL}/api/scoring/weights/reset")
                if r.ok:
                    st.success("Weights reset.")
                else:
                    st.error(r.text)

# Main tabs
tab_eval, tab_evals = st.tabs(["Evaluate", "All Evaluations"])

with tab_eval:
    # JD preview at the top when available, else uploader
    jd_bytes = st.session_state.get("jd_bytes")
    jd_name = st.session_state.get("jd_name")
    jd_mime = st.session_state.get("jd_mime")
    if jd_bytes and jd_name:
        st.subheader("Job Description Preview")
        if jd_mime == "application/pdf":
            import base64
            import streamlit.components.v1 as components
            b64 = base64.b64encode(jd_bytes).decode('utf-8')
            pdf_html = f"""
            <iframe src='data:application/pdf;base64,{b64}' width='100%' height='520' style='border:1px solid rgba(255,255,255,0.1); border-radius:10px;'></iframe>
            """
            components.html(pdf_html, height=540)
        else:
            st.info(f"JD uploaded: {jd_name} (preview not available for this format)")
        # Filename and remove action
        r1, r2 = st.columns([4,1])
        with r1:
            st.caption(f"{jd_name}")
        with r2:
            if st.button("Remove JD"):
                for k in ["jd_bytes", "jd_name", "jd_mime"]:
                    st.session_state.pop(k, None)
                st.rerun()
    else:
        jd_file = st.file_uploader("Upload Job Description (PDF/DOCX/TXT)", type=["pdf","docx","txt"], key="jd_upload")
        if jd_file is not None:
            st.session_state["jd_bytes"] = jd_file.getvalue()
            st.session_state["jd_name"] = jd_file.name
            st.session_state["jd_mime"] = jd_file.type
            st.rerun()

    st.subheader("Job & Resumes")
    c1, c2 = st.columns([2,2])
    with c1:
        # Optional fields tucked away
        with st.expander("Optional: Role & Location"):
            role = st.text_input("Role Title", key="role")
            location = st.text_input("Location", key="location")
    with c2:
        resumes = st.file_uploader("Resumes (one or many)", type=["pdf","docx","txt"], key="resumes", accept_multiple_files=True)
        # Rely on Streamlit's built-in selected file display; avoid duplicate lists/empty boxes

    run_cols = st.columns([2,8])
    with run_cols[0]:
        if st.button("Evaluate / Run Batch", type="primary"):
            # Use JD from session state
            jd_bytes = st.session_state.get("jd_bytes")
            jd_name = st.session_state.get("jd_name")
            if not jd_bytes or not resumes:
                st.warning("Upload a JD and at least one resume.")
            else:
                with st.spinner("Evaluating..."):
                    files = [("jd_file", (jd_name, jd_bytes))] + [("resume_files", (f.name, f.getvalue())) for f in resumes]
                    data = {"role": st.session_state.get("role", ""), "location": st.session_state.get("location", "")}
                    # single vs batch decided by number of resumes
                    if len(resumes) == 1:
                        r = requests.post(f"{API_URL}/api/evaluate", files={"jd_file": files[0][1], "resume_file": files[1][1]}, data=data)
                        if r.ok:
                            st.session_state["last_eval"] = r.json()
                            st.session_state.pop("last_batch", None)
                        else:
                            st.error(r.text)
                    else:
                        r = requests.post(f"{API_URL}/api/evaluate/batch", files=files, data=data)
                        if r.ok:
                            st.session_state["last_batch"] = r.json()
                            st.session_state.pop("last_eval", None)
                        else:
                            st.error(r.text)
    # Results
    st.subheader("Results")
    res = st.session_state.get("last_eval")
    batch = st.session_state.get("last_batch")
    if res:
        left, right = st.columns([1,2])
        with left:
            st.markdown(score_donut(int(res["score"])) if isinstance(res.get("score"), (int,float)) else "", unsafe_allow_html=True)
            st.markdown(verdict_pill(res.get("verdict", "")), unsafe_allow_html=True)
            st.write("Missing Elements:")
            list_missing(res.get("missing", []))
        with right:
            st.write("Feedback")
            st.write(res.get("feedback", ""))
            if res.get("debug"):
                with st.expander("Debug"):
                    st.json(res["debug"])
    elif batch:
        st.caption("Batch summary (click CSV to download)")
        st.table([
            {"#": i, "resume_id": item.get("resume_id"), "job_id": item.get("job_id"), "score": item.get("score"), "verdict": item.get("verdict"), "feedback": (item.get("feedback", "")[:100] + ("..." if len(item.get("feedback", ""))>100 else ""))}
            for i, item in enumerate(batch)
        ])
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(batch[0].keys()))
        writer.writeheader(); writer.writerows(batch)
        st.download_button("Download CSV", data=output.getvalue(), file_name="batch_results.csv", mime="text/csv")
    else:
        st.info("Run an evaluation to see results.")
    

with tab_evals:
    st.subheader("Browse & Search")
    qcol1, qcol2, qcol3, qcol4 = st.columns(4)
    with qcol1:
        q_name = st.text_input("Resume name contains")
    with qcol2:
        q_role = st.text_input("Role contains")
    with qcol3:
        q_loc = st.text_input("Location equals")
    with qcol4:
        q_min = st.slider("Min Score", 0, 100, 50)
    if st.button("Fetch Evaluations"):
        params = {"min_score": q_min}
        if q_role:
            params["role"] = q_role
        if q_loc:
            params["location"] = q_loc
        r = requests.get(f"{API_URL}/api/evaluations", params=params)
        if r.ok:
            data = r.json()
            # Join resume names lazily
            try:
                res_list = requests.get(f"{API_URL}/api/resumes").json()
                name_map = {x.get("id"): (x.get("name") or f"Resume {x.get('id')}") for x in res_list}
            except Exception:
                name_map = {}
            # client-side name filter
            if q_name:
                data = [d for d in data if q_name.lower() in (name_map.get(d.get("resume_id"), "").lower())]

            if data:
                for ev in data:
                    with st.expander(f"{name_map.get(ev.get('resume_id'), ev.get('resume_id'))} • Score {ev.get('score')} • {ev.get('verdict')}"):
                        st.markdown(verdict_pill(ev.get('verdict','')), unsafe_allow_html=True)
                        st.write("Score:", ev.get("score"))
                        st.write("Feedback:")
                        st.write(ev.get("feedback", ""))
                        # Missing JSON is stored as string
                        try:
                            miss = json.loads(ev.get("missing", "[]"))
                        except Exception:
                            miss = []
                        st.write("Missing:")
                        list_missing(miss)
                        cols = st.columns(2)
                        with cols[0]:
                            st.write(f"Job ID: {ev.get('job_id')} | Resume ID: {ev.get('resume_id')}")
                        with cols[1]:
                            if st.button(f"Delete Evaluation #{ev.get('resume_id')}-{ev.get('job_id')}"):
                                # Delete single evaluation by matching IDs
                                # We don't have a single-delete API; fallback: delete by min_score and refetch would be too broad.
                                # For MVP, skip direct delete per-item to avoid unintended wipes.
                                st.warning("Per-item delete not implemented in API; use Maintenance filters for now.")
                # CSV Download
                out2 = io.StringIO(); writer2 = csv.DictWriter(out2, fieldnames=list(data[0].keys())); writer2.writeheader(); writer2.writerows(data)
                st.download_button("Download Search CSV", data=out2.getvalue(), file_name="evaluations.csv", mime="text/csv")
            else:
                st.info("No evaluations match filters.")
        else:
            st.error(r.text)
    # Maintenance actions
    st.subheader("Maintenance")
    if st.button("Delete ALL Evaluations", type="primary"):
        r = requests.delete(f"{API_URL}/api/evaluations")
        if r.ok:
            st.success(f"Deleted: {r.json().get('deleted', 0)} evaluations")
        else:
            st.error(r.text)

    # Unified results are shown only inside the Evaluate tab above

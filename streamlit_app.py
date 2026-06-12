from __future__ import annotations

from pathlib import Path

import streamlit as st
from record_matcher.data import DATA_DIR, load_calendar, load_crm, load_labels
from record_matcher.evaluate import evaluate_cross_source, evaluate_duplicates
from record_matcher.matcher import (
    best_matches,
    calendar_duplicates,
    score_all_pairs,
    score_pair,
    serialize_scores,
)


def format_reason_summary(reasons: dict[str, object]) -> str:
    if not reasons:
        return ""
    return ", ".join(f"{key}: {value}" for key, value in reasons.items() if value is not None)


def main() -> None:
    st.set_page_config(page_title="Record Matcher GUI", layout="wide")
    st.title("Record Matcher Dashboard")
    st.caption("Streamlit interface for CRM/calendar match prediction and duplicate detection.")

    crm_records = load_crm(DATA_DIR)
    calendar_records = load_calendar(DATA_DIR)
    labels = load_labels(DATA_DIR)
    scores = score_all_pairs(crm_records, calendar_records)
    matches = best_matches(scores)
    duplicates = calendar_duplicates(calendar_records)
    cross_eval = evaluate_cross_source(labels, scores)
    dup_eval = evaluate_duplicates(labels, duplicates)

    with st.expander("Evaluation metrics", expanded=True):
        st.subheader("Cross-source match evaluation")
        st.json(cross_eval["metrics"])
        st.subheader("Calendar duplicate evaluation")
        st.json(dup_eval["metrics"])

    st.markdown("---")

    left, right = st.columns(2)

    with left:
        st.subheader("Top CRM-to-calendar Matches")
        top_matches = [
            {
                "crm_id": item.crm_id,
                "calendar_id": item.calendar_id,
                "score": item.score,
                "match": item.match,
                "reasons": format_reason_summary(item.reasons),
            }
            for item in matches[:50]
        ]
        st.table(top_matches)

    with right:
        st.subheader("Calendar Duplicate Candidates")
        top_duplicates = [
            {
                "record_a": item.record_a,
                "record_b": item.record_b,
                "score": item.score,
                "duplicate": item.duplicate,
                "reasons": format_reason_summary(item.reasons),
            }
            for item in duplicates[:50]
        ]
        if top_duplicates:
            st.table(top_duplicates)
        else:
            st.info("No duplicate calendar pairs found.")

    st.markdown("---")

    st.subheader("Lookup specific score")
    crm_id = st.selectbox("Select CRM record", [record["crm_id"] for record in crm_records])
    calendar_id = st.selectbox("Select Calendar event", [record["event_id"] for record in calendar_records])

    if st.button("Show score details"):
        score = score_pair(
            next(record for record in crm_records if record["crm_id"] == crm_id),
            next(record for record in calendar_records if record["event_id"] == calendar_id),
        )
        st.write("### Score details")
        st.write(f"**Match score:** {score.score}")
        st.write(f"**Predicted match:** {score.match}")
        st.write("### Reason breakdown")
        st.json(score.reasons)

    st.markdown("---")
    st.info("Run this app with: `streamlit run streamlit_app.py`")


if __name__ == "__main__":
    main()

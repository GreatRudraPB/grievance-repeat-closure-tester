import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="Grievance Repeat & Closure Signal Tester",
    layout="wide",
)


def default_complaints() -> pd.DataFrame:
    rows = [
        {
            "id": "CMP-101",
            "date": "2026-10-02",
            "ward": "Ward 12 - Shivaji Nagar",
            "department": "Water Supply / PHE",
            "text": "Tap water supply stopped for 4 days, pipeline leak near main road.",
            "status": "Closed",
            "closure_days": 1,
            "remark": "Done",
        },
        {
            "id": "CMP-102",
            "date": "2026-10-14",
            "ward": "Ward 12 - Shivaji Nagar",
            "department": "Water Supply / PHE",
            "text": "Paani nahi aa raha hai subah se, purani leak phir shuru ho gayi.",
            "status": "Closed",
            "closure_days": 1,
            "remark": "Cleared",
        },
        {
            "id": "CMP-103",
            "date": "2026-10-29",
            "ward": "Ward 12 - Shivaji Nagar",
            "department": "Water Supply / PHE",
            "text": "जल आपूर्ति चौथी बार बाधित हुई है, प्रेशर बिल्कुल नहीं है।",
            "status": "Open",
            "closure_days": 0,
            "remark": "",
        },
        {
            "id": "CMP-104",
            "date": "2026-10-08",
            "ward": "Ward 07 - Market Chowk",
            "department": "Municipal / Sanitation",
            "text": "Garbage collection missed for 3 days near market lane.",
            "status": "Closed",
            "closure_days": 4,
            "remark": "Cleared waste and verified spot photo with beat supervisor.",
        },
        {
            "id": "CMP-105",
            "date": "2026-10-19",
            "ward": "Ward 19 - Lake View",
            "department": "Electricity / Distribution",
            "text": "Frequent voltage fluctuation and transformer tripping in evening.",
            "status": "Closed",
            "closure_days": 1,
            "remark": "Checked",
        },
        {
            "id": "CMP-106",
            "date": "2026-10-27",
            "ward": "Ward 19 - Lake View",
            "department": "Electricity / Distribution",
            "text": "Evening voltage drop wapas aa gaya, light bar-bar ja rahi hai.",
            "status": "Open",
            "closure_days": 0,
            "remark": "",
        },
    ]
    return pd.DataFrame(rows)


def detect_theme(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["water", "paani", "pipeline", "leak", "जल", "प्रेशर", "tap"]):
        return "Water Supply & Pipeline"
    if any(k in t for k in ["voltage", "transformer", "light", "bijli", "power", "tripping"]):
        return "Power & Voltage Stability"
    if any(k in t for k in ["garbage", "waste", "sanitation", "kachra", "safai"]):
        return "Sanitation & Waste"
    return "General Civic Service"


def closure_risk_score(row: pd.Series, repeat_count: int) -> tuple[int, str]:
    score = 15
    if row["status"] == "Closed":
        score += 20
    if row["status"] == "Closed" and row["closure_days"] <= 1:
        score += 25
    remark_clean = str(row["remark"]).strip().lower()
    if row["status"] == "Closed" and len(remark_clean) <= 10:
        score += 20
    if repeat_count >= 2:
        score += 20
    score = min(score, 98)

    if score >= 70:
        level = "High Risk (Review Needed)"
    elif score >= 45:
        level = "Medium Risk"
    else:
        level = "Low Risk"
    return score, level


if "complaints_df" not in st.session_state:
    st.session_state.complaints_df = default_complaints()

if "decisions" not in st.session_state:
    st.session_state.decisions = {}

st.title("Grievance Repeat & Closure Signal Tester")
st.caption(
    "Hypothesis & signal tester for repeat-location/service clusters and unverified closure flags. "
    "Actual ground root causes require field/RTI records; do not use for automated adverse action."
)

with st.expander("Add New Complaint to Test Live Repeat & Closure Signals", expanded=False):
    c1, c2, c3 = st.columns(3)
    with c1:
        new_id = st.text_input("Complaint ID", value=f"CMP-{101 + len(st.session_state.complaints_df)}")
        new_date = st.text_input("Date (YYYY-MM-DD)", value="2026-11-05")
    with c2:
        new_ward = st.text_input("Ward / Location", value="Ward 12 - Shivaji Nagar")
        new_dept = st.text_input("Department", value="Water Supply / PHE")
    with c3:
        new_status = st.selectbox("Status", ["Open", "Closed"])
        new_days = st.number_input("Days to Close", min_value=0, max_value=60, value=1)
    new_remark = st.text_input("Closure Remark (Hindi / Hinglish / English)", value="Done")
    new_text = st.text_area(
        "Complaint Description (Hindi / Hinglish / English)",
        value="Paani ka pressure phir kam hai aur pipeline ke paas geelaapan dikh raha hai.",
    )
    if st.button("Add Complaint"):
        new_row = pd.DataFrame(
            [
                {
                    "id": new_id.strip() or f"CMP-{len(st.session_state.complaints_df) + 200}",
                    "date": new_date.strip(),
                    "ward": new_ward.strip(),
                    "department": new_dept.strip(),
                    "text": new_text.strip(),
                    "status": new_status,
                    "closure_days": int(new_days),
                    "remark": new_remark.strip(),
                }
            ]
        )
        st.session_state.complaints_df = pd.concat(
            [st.session_state.complaints_df, new_row], ignore_index=True
        )
        st.rerun()

df = st.session_state.complaints_df.copy()
df["theme"] = df["text"].apply(detect_theme)

cluster_counts = (
    df.groupby(["ward", "department", "theme"], as_index=False)
    .size()
    .rename(columns={"size": "complaint_count"})
)
count_map = {
    (r["ward"], r["department"], r["theme"]): r["complaint_count"]
    for _, r in cluster_counts.iterrows()
}

scores = []
levels = []
for _, r in df.iterrows():
    rep = count_map.get((r["ward"], r["department"], r["theme"]), 1)
    sc, lv = closure_risk_score(r, rep)
    scores.append(sc)
    levels.append(lv)

df["repeat_in_cluster"] = [
    count_map.get((r["ward"], r["department"], r["theme"]), 1) for _, r in df.iterrows()
]
df["closure_risk_score"] = scores
df["risk_level"] = levels

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Complaints", len(df))
m2.metric("Repeat Clusters (>=2)", int((cluster_counts["complaint_count"] >= 2).sum()))
m3.metric("High Risk Closures", int((df["risk_level"] == "High Risk (Review Needed)").sum()))
m4.metric("Reviewed by Officer", len(st.session_state.decisions))

st.subheader("1. Repeat Location + Service Clusters")
repeat_clusters = cluster_counts[cluster_counts["complaint_count"] >= 2].sort_values(
    "complaint_count", ascending=False
)
if repeat_clusters.empty:
    st.info("No repeat cluster with >= 2 complaints yet.")
else:
    for _, cl in repeat_clusters.iterrows():
        st.markdown(
            f"**{cl['ward']}** | *{cl['department']}* | Theme: **{cl['theme']}** — "
            f"**{cl['complaint_count']} complaints**"
        )
        st.write(
            "Suggested field check: Inspect recurring spot/line logs and verify whether prior closures "
            "had ground proof before closing again without verification notes."
        )

st.subheader("2. Complaint Closure Risk & Officer Review Loop")
for idx, r in df.iterrows():
    with st.container(border=True):
        top_l, top_r = st.columns([3, 1])
        with top_l:
            st.markdown(
                f"**{r['id']}** ({r['date']}) — **{r['ward']}** | {r['department']} | *{r['theme']}*"
            )
            st.write(r["text"])
            st.caption(
                f"Status: {r['status']} | Days to close: {r['closure_days']} | "
                f"Repeat in cluster: {r['repeat_in_cluster']} | Remark: {r['remark'] or 'N/A'}"
            )
        with top_r:
            st.metric("Closure Risk", f"{r['closure_risk_score']}/100")
            st.caption(r["risk_level"])
            current_choice = st.session_state.decisions.get(r["id"], "Pending")
            choice = st.selectbox(
                "Officer Review",
                ["Pending", "Accept Flag", "Reject Flag"],
                index=["Pending", "Accept Flag", "Reject Flag"].index(current_choice),
                key=f"rev_{r['id']}_{idx}",
            )
            st.session_state.decisions[r["id"]] = choice

st.subheader("3. All Records Table")
st.dataframe(df, use_container_width=True)
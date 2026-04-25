import os
from datetime import datetime, timedelta, timezone
import requests
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Morning Market Brief", page_icon="📈", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1rem; padding-bottom: 2rem; max-width: 1450px;}
div[data-testid='stMetric'] {background: rgba(17,24,39,.04); border: 1px solid rgba(148,163,184,.25); padding: 14px; border-radius: 16px;}
[data-testid='stSidebar'] {border-right: 1px solid rgba(148,163,184,.18);}
</style>
""", unsafe_allow_html=True)

CATALYST_KEYWORDS = {
    "Macro": ["cpi","inflation","payroll","jobs","gdp","fed","fomc","rates","treasury","pce","ism","yield"],
    "Earnings": ["earnings","guidance","revenue","eps","quarter","forecast","results","outlook"],
    "M&A": ["merger","acquisition","acquire","buyout","deal","takeover"],
    "Regulation": ["sec","antitrust","regulation","ban","lawsuit","court","fine","probe"],
    "Geopolitics": ["tariff","sanction","war","conflict","election","china","russia","oil","middle east"],
}

@st.cache_data(ttl=900)
def fetch_marketaux(api_key, hours_back=12, limit=100):
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=hours_back)
    url = "https://api.marketaux.com/v1/news/all"
    params = {
        "api_token": api_key,
        "language": "en",
        "filter_entities": "true",
        "published_after": start.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "published_before": end.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "sort": "desc",
        "limit": limit,
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json().get("data", [])


def classify_catalyst(text: str) -> str:
    t = (text or "").lower()
    scores = {k: sum(1 for kw in kws if kw in t) for k, kws in CATALYST_KEYWORDS.items()}
    label = max(scores, key=scores.get)
    return label if scores[label] > 0 else "Other"


def impact_score(item):
    text = f"{item.get('title','')} {item.get('description','')}"
    catalyst = classify_catalyst(text)
    catalyst_weight = {"Macro": 5, "Geopolitics": 5, "Earnings": 4, "M&A": 4, "Regulation": 4, "Other": 1}[catalyst]
    entities = item.get("entities") or []
    tickers = [e.get("symbol") for e in entities if e.get("symbol")]
    breadth = 3 if len(set(tickers)) >= 5 else 2 if len(set(tickers)) >= 2 else 1
    sentiment = str(item.get("sentiment", "neutral")).lower()
    sentiment_weight = 2 if sentiment == "negative" else 1
    score = catalyst_weight * 0.55 + breadth * 0.30 + sentiment_weight * 0.15
    tier = "High" if score >= 3.8 else "Medium" if score >= 2.6 else "Low"
    return catalyst, sorted(set(tickers))[:8], round(score, 2), tier


def build_df(items):
    rows = []
    for item in items:
        catalyst, tickers, score, tier = impact_score(item)
        rows.append({
            "published_at": item.get("published_at"),
            "title": item.get("title", ""),
            "description": item.get("description", ""),
            "source": item.get("source", ""),
            "url": item.get("url", ""),
            "catalyst": catalyst,
            "tickers": ", ".join(tickers),
            "ticker_count": len(tickers),
            "sentiment": item.get("sentiment", "neutral"),
            "impact_score": score,
            "impact_tier": tier,
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["published_at"] = pd.to_datetime(df["published_at"], errors="coerce", utc=True)
        df = df.sort_values(["impact_score", "published_at"], ascending=[False, False])
    return df


def summary_text(df: pd.DataFrame) -> str:
    if df.empty:
        return "No overnight stories were loaded. Add your API key and refresh."
    sections = []
    for tier, topn in [("High", 5), ("Medium", 5)]:
        part = df[df["impact_tier"] == tier].head(topn)
        if not part.empty:
            sections.append(f"{tier} impact:")
            for _, r in part.iterrows():
                sections.append(f"- {r['title']} ({r['catalyst']}; {r['tickers'] or 'no tickers tagged'})")
            sections.append("")
    return "\n".join(sections).strip()


def download_summary(df: pd.DataFrame):
    stamp = datetime.now().strftime("%Y-%m-%d")
    return f"Morning Market Brief — {stamp}\n\n" + summary_text(df)

st.title("📈 Morning Market Brief")
st.caption("A ready-to-use dashboard for scanning overnight market news before the cash open.")

with st.sidebar:
    st.header("Controls")
    api_key = st.text_input("Marketaux API key", value=os.getenv("MARKETAUX_API_KEY", ""), type="password", help="Create a free key at marketaux.com")
    hours_back = st.slider("Scan window (hours)", 6, 24, 12)
    row_limit = st.slider("Max stories", 25, 200, 100, step=25)
    tiers = st.multiselect("Impact tiers", ["High", "Medium", "Low"], default=["High", "Medium"])
    catalysts = st.multiselect("Catalysts", ["Macro", "Earnings", "M&A", "Regulation", "Geopolitics", "Other"], default=[])
    st.markdown("Tip: start with High + Medium to keep the briefing clean.")

if not api_key:
    st.info("Add your API key in the sidebar. The app will then fetch overnight news automatically.")
    st.stop()

try:
    raw = fetch_marketaux(api_key, hours_back=hours_back, limit=row_limit)
    df = build_df(raw)
except Exception as e:
    st.error(f"Could not load overnight news: {e}")
    st.stop()

if catalysts:
    df = df[df["catalyst"].isin(catalysts)]
df = df[df["impact_tier"].isin(tiers)]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Stories", int(len(df)))
m2.metric("High impact", int((df["impact_tier"] == "High").sum()) if not df.empty else 0)
m3.metric("Average score", round(df["impact_score"].mean(), 2) if not df.empty else 0)
m4.metric("Unique catalysts", int(df["catalyst"].nunique()) if not df.empty else 0)

col1, col2 = st.columns([1.15, 0.85])

with col1:
    st.subheader("Morning summary")
    summary = summary_text(df)
    st.code(summary, language="markdown")
    st.download_button("Download summary", data=download_summary(df), file_name=f"morning_market_brief_{datetime.now().strftime('%Y%m%d')}.txt")

    st.subheader("Headline feed")
    if df.empty:
        st.warning("No rows match the selected filters.")
    else:
        st.dataframe(
            df[["published_at", "impact_tier", "impact_score", "catalyst", "tickers", "title", "source", "url"]],
            use_container_width=True,
            hide_index=True,
        )

with col2:
    st.subheader("Impact by catalyst")
    if not df.empty:
        by_cat = df.groupby("catalyst", as_index=False)["impact_score"].mean().sort_values("impact_score", ascending=False)
        fig_bar = px.bar(by_cat, x="catalyst", y="impact_score", color="catalyst")
        fig_bar.update_layout(showlegend=False, margin=dict(l=10, r=10, t=10, b=10), height=300)
        st.plotly_chart(fig_bar, use_container_width=True)

        scatter = df.copy()
        scatter["hour"] = scatter["published_at"].dt.floor("h")
        fig_scatter = px.scatter(scatter, x="hour", y="impact_score", color="impact_tier", size="ticker_count", hover_data=["title", "catalyst", "tickers"])
        fig_scatter.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320)
        st.plotly_chart(fig_scatter, use_container_width=True)

st.subheader("Setup guide")
with st.expander("Open quick-start steps", expanded=False):
    st.markdown(
        """
1. Create a free API key at Marketaux.
2. Save it in `.streamlit/secrets.toml` or set `MARKETAUX_API_KEY` in your environment.
3. Install packages with `pip install -r requirements.txt`.
4. Start the app with `streamlit run app.py`.
5. For hosted deployment, upload this folder to GitHub and deploy on Streamlit Community Cloud.
        """
    )

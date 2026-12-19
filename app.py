import html
import json
import re
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="ShortlistHQ — Beat the ATS & Get Shortlisted",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="auto",
)

# --- CONFIGURATION ---
BRAND_NAME = "ShortlistHQ"
SUPPORT_EMAIL = "support.shortlisthq@gmail.com"
PAYMENT_URL = "https://rzp.io/l/YOUR_LINK_HERE"  # Replace with your Razorpay Payment Page URL
PRICE = "₹99"
MODEL_ID = "gemini-2.5-flash"
MAX_FREE_SCANS = 3

# --- SAMPLE DATA FOR INSTANT DEMO ---
SAMPLE_RESUME = """Aarav Deshmukh
Pune, India | aarav.example@email.com | +91 98XXXXXX10

SUMMARY
Business & Data Analyst with 3 years of experience building dashboards and reporting workflows for finance operations.

EXPERIENCE
Analyst — FinOps Solutions Pvt. (2023 – Present)
- Made weekly Power BI dashboards for the finance team.
- Responsible for extracting data using SQL queries from internal databases.
- Worked with Excel spreadsheets to track monthly costs and billing reports.
- Helped automate recurring email updates for managers.

Junior Analyst — MetricCore Services (2022 – 2023)
- Prepared monthly KPI presentations in PowerPoint.
- Cleaned CSV files and validated records before reporting deadlines.

EDUCATION
MBA (Business Analytics), Savitribai Phule Pune University (2022)

SKILLS
SQL, Power BI, Excel, PowerPoint, Reporting, Data Cleaning"""

SAMPLE_JD = """Senior Data & BI Analyst — FinTech Analytics Team

We are looking for a data-driven Senior BI Analyst to own executive reporting, revenue leakage tracking, and self-serve analytics.

Key Responsibilities:
- Build scalable Power BI and ThoughtSpot/Tableau dashboards with automated refresh pipelines.
- Write optimized SQL and Python scripts for ETL validation, cohort analysis, and ad-hoc deep dives.
- Partner with Finance, Product, and Engineering stakeholders to define KPIs and track cost savings.
- Migrate legacy Excel/CSV reports to cloud data warehouses (Snowflake or Databricks).
- Present actionable recommendations to leadership with measurable business impact.

Requirements:
- 3+ years in BI, Product Analytics, or FinOps Analytics.
- Strong proficiency in SQL, Python (Pandas), Power BI (DAX), and cloud warehouses (Snowflake/BigQuery).
- Experience with ETL automation, data quality validation, and A/B or root-cause analysis.
- Excellent stakeholder communication and agile delivery experience."""


# --- HELPERS ---
def render_html(markup: str) -> None:
    """Strip leading whitespace so Streamlit Markdown never parses HTML blocks as code."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def parse_json_safe(raw_text: str) -> dict | None:
    if not raw_text:
        return None
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            try:
                data = json.loads(match.group(0))
                return data if isinstance(data, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def simple_md_to_html(md_text: str) -> str:
    """Convert basic AI Markdown safely to clean print-ready HTML using stdlib only."""
    lines = md_text.splitlines()
    out = []
    in_list = False

    def inline_fmt(s: str) -> str:
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
        return s

    for raw in lines:
        line = raw.strip()
        if not line:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if line.startswith("### "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h3>{inline_fmt(line[4:])}</h3>")
        elif line.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{inline_fmt(line[3:])}</h2>")
        elif line.startswith("# "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h1>{inline_fmt(line[2:])}</h1>")
        elif re.match(r"^[-*•]\s+", line):
            if not in_list:
                out.append("<ul>")
                in_list = True
            item = re.sub(r"^[-*•]\s+", "", line)
            out.append(f"<li>{inline_fmt(item)}</li>")
        elif line == "---":
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<hr>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{inline_fmt(line)}</p>")

    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def build_printable_html(pack: dict) -> str:
    resume_html = simple_md_to_html(pack.get("optimized_resume", ""))
    cover_html = simple_md_to_html(pack.get("cover_letter_and_dm", ""))
    qa_html = simple_md_to_html(pack.get("interview_qa", ""))

    template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ShortlistHQ — Complete Application Pack</title>
<style>
  @page { margin: 14mm; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
    color: #0F172A; background: #F8FAFC; margin: 0; padding: 24px; line-height: 1.55;
  }
  .wrap { max-width: 820px; margin: 0 auto; }
  .banner {
    background: linear-gradient(135deg, #1E3A8A, #4F46E5); color: #FFFFFF;
    padding: 20px 26px; border-radius: 12px; margin-bottom: 20px;
  }
  .banner h1 { margin: 0 0 4px 0; font-size: 22px; }
  .banner p { margin: 0; opacity: 0.9; font-size: 13px; }
  .tip {
    background: #EEF2FF; border: 1px solid #C7D2FE; color: #312E81;
    padding: 10px 14px; border-radius: 8px; font-size: 13px; margin-bottom: 18px;
  }
  .card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
    padding: 22px 26px; margin-bottom: 18px; page-break-inside: avoid;
  }
  .card-tag {
    display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: 0.06em;
    text-transform: uppercase; color: #4338CA; background: #EEF2FF;
    padding: 4px 10px; border-radius: 999px; margin-bottom: 10px;
  }
  h1, h2, h3 { color: #0F172A; margin-top: 14px; margin-bottom: 6px; }
  h2 { font-size: 18px; border-bottom: 1px solid #E2E8F0; padding-bottom: 5px; }
  h3 { font-size: 15px; }
  ul { padding-left: 20px; margin: 6px 0 10px 0; }
  li { margin-bottom: 5px; font-size: 14px; }
  p { margin: 6px 0 10px 0; font-size: 14px; }
  .footer { text-align: center; font-size: 12px; color: #64748B; margin-top: 20px; }
  @media print {
    body { background: #FFFFFF; padding: 0; }
    .tip { display: none; }
    .card { border: none; padding: 8px 0; page-break-before: always; }
    .card.first { page-break-before: auto; }
  }
</style>
</head>
<body>
<div class="wrap">
  <div class="banner">
    <h1>ShortlistHQ — Tailored Application Pack</h1>
    <p>Prepared for your target role | Advisory AI draft — review dates & metrics before sending.</p>
  </div>
  <div class="tip"><strong>Save as PDF:</strong> Press <b>Ctrl + P</b> (Windows) or <b>Cmd + P</b> (Mac) and choose <b>Save as PDF</b>.</div>
  <div class="card first"><span class="card-tag">Section 1 • ATS-Optimized Resume</span>__RESUME__</div>
  <div class="card"><span class="card-tag">Section 2 • Cover Letter & Recruiter DM</span>__COVER__</div>
  <div class="card"><span class="card-tag">Section 3 • 10 Interview Q&As (STAR Format)</span>__QA__</div>
  <div class="footer">Generated by ShortlistHQ • Support: __EMAIL__</div>
</div>
</body>
</html>"""
    return (
        template.replace("__RESUME__", resume_html)
        .replace("__COVER__", cover_html)
        .replace("__QA__", qa_html)
        .replace("__EMAIL__", html.escape(SUPPORT_EMAIL))
    )


def build_score_gauge_svg(score: int) -> str:
    clamped = max(0, min(100, int(score)))
    radius = 52
    circumference = 2 * 3.14159 * radius
    offset = circumference * (1 - clamped / 100)
    if clamped >= 75:
        stroke = "#059669"
        bg_ring = "#D1FAE5"
        label = "Strong Match"
        badge_bg = "#ECFDF5"
        badge_fg = "#065F46"
    elif clamped >= 50:
        stroke = "#D97706"
        bg_ring = "#FEF3C7"
        label = "Needs Tuning"
        badge_bg = "#FFFBEB"
        badge_fg = "#92400E"
    else:
        stroke = "#DC2626"
        bg_ring = "#FEE2E2"
        label = "High Filter Risk"
        badge_bg = "#FEF2F2"
        badge_fg = "#991B1B"

    return f"""
<div class="gauge-wrap">
  <svg width="140" height="140" viewBox="0 0 140 140" aria-label="ATS Match Score">
    <circle cx="70" cy="70" r="{radius}" fill="none" stroke="{bg_ring}" stroke-width="12"/>
    <circle cx="70" cy="70" r="{radius}" fill="none" stroke="{stroke}" stroke-width="12"
      stroke-linecap="round" stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{offset:.1f}"
      transform="rotate(-90 70 70)"/>
    <text x="70" y="67" text-anchor="middle" font-size="30" font-weight="800" fill="#0F172A"
      font-family="Plus Jakarta Sans, Inter, sans-serif">{clamped}</text>
    <text x="70" y="88" text-anchor="middle" font-size="12" font-weight="600" fill="#64748B"
      font-family="Inter, sans-serif">OUT OF 100</text>
  </svg>
  <span class="gauge-badge" style="background:{badge_bg};color:{badge_fg};">{label}</span>
</div>
"""


# --- GLOBAL CSS THEME (LIGHT EDITORIAL SAAS • INDIGO + EMERALD) ---
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {
  --ink: #0F172A;
  --muted: #475569;
  --soft: #64748B;
  --line: #E2E8F0;
  --indigo: #3730A3;
  --indigo-bright: #4F46E5;
  --indigo-soft: #EEF2FF;
  --emerald: #059669;
  --emerald-soft: #ECFDF5;
  --coral: #DC2626;
  --coral-soft: #FEF2F2;
  --amber: #D97706;
  --amber-soft: #FFFBEB;
}

/* Base canvas — consistent light editorial theme even if OS is in dark mode */
html, body, [data-testid="stAppViewContainer"] {
  background-color: #F8FAFC !important;
  background-image:
    radial-gradient(at 12% 4%, rgba(79, 70, 229, 0.11) 0px, transparent 42%),
    radial-gradient(at 88% 8%, rgba(16, 185, 129, 0.09) 0px, transparent 38%) !important;
  color: var(--ink) !important;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

[data-testid="stHeader"] {
  background: transparent !important;
}

#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

.block-container {
  max-width: 1120px !important;
  padding-top: 1.5rem !important;
  padding-bottom: 3rem !important;
}

/* Force crisp ink text across light surfaces */
[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] label,
[data-testid="stAppViewContainer"] h1,
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3 {
  color: var(--ink);
}

/* Sidebar styling */
[data-testid="stSidebar"] {
  background: #FFFFFF !important;
  border-right: 1px solid var(--line) !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
  color: var(--ink) !important;
}

/* Top Nav */
.hq-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  padding: 6px 2px 16px 2px;
  border-bottom: 1px solid rgba(226, 232, 240, 0.8);
  margin-bottom: 20px;
}
.hq-brand {
  display: flex;
  align-items: center;
  gap: 10px;
}
.hq-logo-text {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 21px;
  font-weight: 800;
  color: #0F172A;
  letter-spacing: -0.02em;
}
.hq-logo-tag {
  font-size: 11.5px;
  color: #475569;
  font-weight: 500;
}
.hq-nav-pill {
  background: #ECFDF5;
  color: #065F46;
  border: 1px solid #A7F3D0;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}

/* Hero Banner */
.hero-card {
  display: grid;
  grid-template-columns: 1.35fr 1fr;
  gap: 24px;
  align-items: center;
  background: linear-gradient(135deg, #FFFFFF 0%, #F5F7FF 100%);
  border: 1px solid #DCE3F8;
  border-radius: 20px;
  padding: 28px 32px;
  box-shadow: 0 12px 32px -12px rgba(30, 58, 138, 0.14);
  margin-bottom: 18px;
}
.hero-eyebrow {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #3730A3;
  background: #EEF2FF;
  border: 1px solid #C7D2FE;
  padding: 4px 11px;
  border-radius: 999px;
  margin-bottom: 12px;
}
.hero-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: clamp(26px, 3.6vw, 39px);
  font-weight: 800;
  line-height: 1.13;
  letter-spacing: -0.025em;
  color: #0F172A;
  margin: 0 0 12px 0;
}
.hero-accent {
  background: linear-gradient(90deg, #1E3A8A, #4F46E5, #059669);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.hero-sub {
  font-size: 15.5px;
  line-height: 1.55;
  color: #475569;
  margin: 0 0 16px 0;
  max-width: 540px;
}
.trust-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.trust-chip {
  font-size: 12px;
  font-weight: 600;
  color: #1E293B;
  background: #FFFFFF;
  border: 1px solid #CBD5E1;
  padding: 5px 10px;
  border-radius: 8px;
}
.hero-visual {
  display: flex;
  justify-content: center;
  align-items: center;
}

/* 3-Step Journey Strip */
.steps-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 22px;
}
.step-card {
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 14px;
  padding: 13px 16px;
  display: flex;
  align-items: flex-start;
  gap: 11px;
}
.step-num {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: linear-gradient(135deg, #3730A3, #4F46E5);
  color: #FFFFFF;
  font-weight: 700;
  font-size: 12.5px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.step-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700;
  font-size: 13.5px;
  color: #0F172A;
  margin: 0 0 2px 0;
}
.step-desc {
  font-size: 12px;
  color: #64748B;
  margin: 0;
  line-height: 1.4;
}

/* Workspace Section Header */
.ws-head {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: #0F172A;
  margin: 6px 0 4px 0;
}
.ws-sub {
  font-size: 13px;
  color: #64748B;
  margin: 0 0 10px 0;
}

/* Inputs */
[data-testid="stTextArea"] textarea,
[data-testid="stTextInput"] input {
  background-color: #FFFFFF !important;
  color: #0F172A !important;
  border: 1.5px solid #CBD5E1 !important;
  border-radius: 12px !important;
  font-size: 13.5px !important;
  line-height: 1.5 !important;
}
[data-testid="stTextArea"] textarea:focus,
[data-testid="stTextInput"] input:focus {
  border-color: #4F46E5 !important;
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.14) !important;
}

/* Buttons */
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #1E3A8A 0%, #4F46E5 100%) !important;
  color: #FFFFFF !important;
  border: none !important;
  border-radius: 12px !important;
  padding: 0.72rem 1.25rem !important;
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-weight: 700 !important;
  font-size: 15px !important;
  box-shadow: 0 8px 20px -6px rgba(55, 48, 163, 0.45) !important;
  transition: transform 0.12s ease, box-shadow 0.12s ease !important;
}
.stButton > button[kind="primary"]:hover {
  transform: translateY(-1px) !important;
  box-shadow: 0 12px 24px -6px rgba(55, 48, 163, 0.52) !important;
}
.stButton > button[kind="primary"] p { color: #FFFFFF !important; }

.stButton > button[kind="secondary"],
.stDownloadButton > button {
  background: #FFFFFF !important;
  color: #1E293B !important;
  border: 1.5px solid #CBD5E1 !important;
  border-radius: 10px !important;
  font-weight: 600 !important;
}
.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button:hover {
  border-color: #4F46E5 !important;
  color: #3730A3 !important;
}
.stButton > button[kind="secondary"] p,
.stDownloadButton > button p { color: #1E293B !important; }

[data-testid="stLinkButton"] a {
  background: linear-gradient(135deg, #059669 0%, #047857 100%) !important;
  color: #FFFFFF !important;
  border: none !important;
  border-radius: 12px !important;
  padding: 0.72rem 1.25rem !important;
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-weight: 700 !important;
  font-size: 15px !important;
  text-decoration: none !important;
  box-shadow: 0 8px 20px -6px rgba(5, 150, 105, 0.45) !important;
}
[data-testid="stLinkButton"] a p { color: #FFFFFF !important; }

/* Score Dashboard */
.score-panel {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 24px;
  align-items: center;
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 18px;
  padding: 22px 26px;
  box-shadow: 0 10px 26px -14px rgba(15, 23, 42, 0.14);
  margin: 14px 0 16px 0;
}
.gauge-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.gauge-badge {
  font-size: 11.5px;
  font-weight: 700;
  padding: 4px 12px;
  border-radius: 999px;
}
.verdict-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 21px;
  font-weight: 800;
  color: #0F172A;
  margin: 0 0 6px 0;
}
.verdict-body {
  font-size: 14.5px;
  color: #334155;
  line-height: 1.55;
  margin: 0 0 12px 0;
}
.quick-win {
  background: #EEF2FF;
  border-left: 4px solid #4F46E5;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 13.5px;
  color: #1E1B4B;
}

/* Keyword Pills & Risks */
.diag-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 14px;
}
.diag-card {
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 14px;
  padding: 16px 18px;
}
.diag-card h4 {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 14px;
  font-weight: 700;
  color: #0F172A;
  margin: 0 0 10px 0;
}
.pill-wrap { display: flex; flex-wrap: wrap; gap: 7px; }
.pill-miss {
  background: #FEF2F2; color: #991B1B; border: 1px solid #FECACA;
  font-size: 12.5px; font-weight: 600; padding: 5px 11px; border-radius: 999px;
}
.pill-hit {
  background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0;
  font-size: 12.5px; font-weight: 600; padding: 5px 11px; border-radius: 999px;
}
.risk-item {
  background: #FFFBEB;
  border: 1px solid #FDE68A;
  border-left: 4px solid #D97706;
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 13.5px;
  color: #78350F;
  margin-bottom: 8px;
}

/* Blurred Pro Preview Cards (Zeigarnik Effect) */
.paywall-box {
  background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
  border-radius: 20px;
  padding: 26px 28px;
  color: #FFFFFF;
  margin-top: 16px;
  box-shadow: 0 18px 40px -14px rgba(15, 23, 42, 0.35);
}
.pw-eyebrow {
  display: inline-block;
  background: rgba(16, 185, 129, 0.18);
  color: #6EE7B7;
  border: 1px solid rgba(110, 231, 183, 0.35);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: 4px 10px;
  border-radius: 999px;
  margin-bottom: 10px;
}
.pw-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 24px;
  font-weight: 800;
  color: #FFFFFF !important;
  margin: 0 0 6px 0;
}
.pw-sub {
  font-size: 14px;
  color: #CBD5E1 !important;
  margin: 0 0 18px 0;
}
.preview-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 18px;
}
.preview-card {
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 13px;
  padding: 14px;
  position: relative;
  overflow: hidden;
}
.preview-head {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 13px;
  font-weight: 700;
  color: #FFFFFF !important;
  margin: 0 0 8px 0;
}
.blur-lines {
  filter: blur(4px);
  user-select: none;
  pointer-events: none;
  font-size: 11.5px;
  line-height: 1.5;
  color: #E2E8F0 !important;
}
.lock-tag {
  position: absolute;
  bottom: 10px;
  right: 10px;
  background: rgba(15, 23, 42, 0.85);
  border: 1px solid rgba(255, 255, 255, 0.25);
  color: #FDE68A;
  font-size: 10.5px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 999px;
}
.price-anchor {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px;
  margin: 4px 0 6px 0;
}
.price-big {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 32px;
  font-weight: 800;
  color: #6EE7B7 !important;
}
.price-note {
  font-size: 13px;
  color: #CBD5E1 !important;
}

/* Unlocked Pack Panel */
.unlocked-banner {
  background: linear-gradient(135deg, #ECFDF5, #EEF2FF);
  border: 1.5px solid #A7F3D0;
  border-radius: 14px;
  padding: 14px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0;
}

/* Educational Cards */
.edu-section-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 20px;
  font-weight: 800;
  color: #0F172A;
  margin: 28px 0 4px 0;
}
.edu-section-sub {
  font-size: 13.5px;
  color: #64748B;
  margin: 0 0 14px 0;
}
.edu-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  margin-bottom: 18px;
}
.edu-card {
  background: #FFFFFF;
  border: 1px solid #E2E8F0;
  border-radius: 14px;
  padding: 18px;
}
.edu-icon {
  font-size: 22px;
  margin-bottom: 6px;
}
.edu-title {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-size: 14.5px;
  font-weight: 700;
  color: #0F172A;
  margin: 0 0 6px 0;
}
.edu-text {
  font-size: 13px;
  color: #475569;
  line-height: 1.5;
  margin: 0;
}

/* Responsive mobile layout */
@media (max-width: 780px) {
  .hero-card { grid-template-columns: 1fr; padding: 20px; }
  .steps-grid { grid-template-columns: 1fr; }
  .score-panel { grid-template-columns: 1fr; text-align: center; }
  .diag-grid { grid-template-columns: 1fr; }
  .preview-grid { grid-template-columns: 1fr; }
  .edu-grid { grid-template-columns: 1fr; }
}
</style>
"""

render_html(CUSTOM_CSS)

# --- SECRETS CHECK ---
api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
VALID_CODE = st.secrets.get("PRO_UNLOCK_CODE", "ATSPRO2026").strip().upper()

if not api_key:
    st.error(
        f"Service configuration incomplete (`GEMINI_API_KEY` missing in Streamlit Secrets). "
        f"If you are a visitor, please notify {SUPPORT_EMAIL}."
    )
    st.stop()

client = genai.Client(api_key=api_key)

# --- SESSION STATE & CALLBACKS ---
st.session_state.setdefault("unlock_code", "")
st.session_state.setdefault("sidebar_code_input", "")
st.session_state.setdefault("inline_code_input", "")
st.session_state.setdefault("resume_input", "")
st.session_state.setdefault("jd_input", "")
st.session_state.setdefault("free_scan_count", 0)


def sync_from_sidebar() -> None:
    val = st.session_state["sidebar_code_input"]
    st.session_state["unlock_code"] = val
    st.session_state["inline_code_input"] = val


def sync_from_inline() -> None:
    val = st.session_state["inline_code_input"]
    st.session_state["unlock_code"] = val
    st.session_state["sidebar_code_input"] = val


def load_sample_data() -> None:
    st.session_state["resume_input"] = SAMPLE_RESUME
    st.session_state["jd_input"] = SAMPLE_JD
    st.session_state.pop("free_report", None)
    st.session_state.pop("pro_pack", None)


def clear_inputs() -> None:
    st.session_state["resume_input"] = ""
    st.session_state["jd_input"] = ""
    st.session_state.pop("free_report", None)
    st.session_state.pop("pro_pack", None)


is_unlocked = bool(st.session_state["unlock_code"].strip().upper() == VALID_CODE)

# --- SIDEBAR ---
with st.sidebar:
    render_html(
        """
<div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">
  <svg width="28" height="28" viewBox="0 0 36 36" fill="none">
    <rect width="36" height="36" rx="10" fill="url(#sbGrad)"/>
    <circle cx="18" cy="18" r="9" stroke="#FFFFFF" stroke-width="2.4"/>
    <path d="M14 18.2L16.8 21L22.5 15" stroke="#6EE7B7" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    <defs>
      <linearGradient id="sbGrad" x1="0" y1="0" x2="36" y2="36">
        <stop stop-color="#1E3A8A"/>
        <stop offset="1" stop-color="#4F46E5"/>
      </linearGradient>
    </defs>
  </svg>
  <span style="font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:17px;color:#0F172A;">ShortlistHQ</span>
</div>
"""
    )
    st.markdown("### 🔓 Pro Access Unlock")
    st.text_input(
        "Enter your unlock code",
        type="password",
        key="sidebar_code_input",
        on_change=sync_from_sidebar,
        placeholder="Paste code after payment",
    )
    if is_unlocked:
        st.success("✅ Pro Pass Active — Generate your full pack anytime.")
    else:
        st.caption(f"Run your free ATS diagnostic first, then unlock the complete pack once for {PRICE}.")
        st.link_button(f"Get Pro Code ({PRICE}) →", PAYMENT_URL, use_container_width=True)

    st.markdown("---")
    render_html(
        """
<div style="font-size:12.5px;color:#475569;line-height:1.55;">
  <div style="font-weight:700;color:#0F172A;margin-bottom:6px;">💡 Quick Tips for Accurate Scoring</div>
  • Copy plain text from your PDF/Word resume.<br>
  • Include the full JD (responsibilities + requirements).<br>
  • Keep your Pro HTML download and print it to PDF.
</div>
"""
    )
    st.markdown("---")
    st.caption(f"Need help? **{SUPPORT_EMAIL}**")


# --- TOP BRAND BAR ---
render_html(
    """
<div class="hq-nav">
  <div class="hq-brand">
    <svg width="36" height="36" viewBox="0 0 36 36" fill="none">
      <rect width="36" height="36" rx="10" fill="url(#hqGrad)"/>
      <circle cx="18" cy="18" r="9" stroke="#FFFFFF" stroke-width="2.4"/>
      <path d="M14 18.2L16.8 21L22.5 15" stroke="#6EE7B7" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <defs>
        <linearGradient id="hqGrad" x1="0" y1="0" x2="36" y2="36">
          <stop stop-color="#1E3A8A"/>
          <stop offset="1" stop-color="#4F46E5"/>
        </linearGradient>
      </defs>
    </svg>
    <div>
      <div class="hq-logo-text">ShortlistHQ</div>
      <div class="hq-logo-tag">ATS Diagnostics &amp; Career Prep Studio</div>
    </div>
  </div>
  <div class="hq-nav-pill">● Free Instant Scan &bull; No Signup Required</div>
</div>
"""
)

# --- HERO SECTION (WITH INLINE SVG SAAS ILLUSTRATION) ---
render_html(
    """
<div class="hero-card">
  <div>
    <span class="hero-eyebrow">Built for Modern Job Seekers</span>
    <h1 class="hero-title">Stop Getting Filtered Out. <span class="hero-accent">Get Shortlisted.</span></h1>
    <p class="hero-sub">
      Compare your resume against any job description in ~10 seconds. See your exact ATS keyword gaps, rejection risks, and how hiring filters read your profile—before you hit Apply.
    </p>
    <div class="trust-row">
      <span class="trust-chip">⚡ 10-Sec Diagnosis</span>
      <span class="trust-chip">🔒 Private &amp; Zero Storage</span>
      <span class="trust-chip">🎯 Role-Specific Rewrites</span>
    </div>
  </div>
  <div class="hero-visual">
    <svg width="310" height="215" viewBox="0 0 310 215" fill="none" xmlns="http://www.w3.org/2000/svg">
      <rect x="26" y="16" width="196" height="184" rx="16" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.5"/>
      <rect x="44" y="34" width="84" height="10" rx="5" fill="#1E293B"/>
      <rect x="44" y="51" width="118" height="6" rx="3" fill="#94A3B8"/>
      <line x1="44" y1="68" x2="204" y2="68" stroke="#E2E8F0" stroke-width="1.5"/>
      <rect x="44" y="82" width="152" height="7" rx="3.5" fill="#CBD5E1"/>
      <rect x="44" y="96" width="128" height="7" rx="3.5" fill="#CBD5E1"/>
      <rect x="44" y="114" width="60" height="18" rx="9" fill="#ECFDF5" stroke="#6EE7B7"/>
      <text x="74" y="126.5" text-anchor="middle" font-size="9" font-weight="700" fill="#065F46" font-family="Inter, sans-serif">SQL &amp; BI</text>
      <rect x="110" y="114" width="64" height="18" rx="9" fill="#FEF2F2" stroke="#FCA5A5"/>
      <text x="142" y="126.5" text-anchor="middle" font-size="9" font-weight="700" fill="#991B1B" font-family="Inter, sans-serif">Python</text>
      <rect x="44" y="144" width="145" height="7" rx="3.5" fill="#E2E8F0"/>
      <rect x="44" y="158" width="115" height="7" rx="3.5" fill="#E2E8F0"/>
      <rect x="44" y="172" width="132" height="7" rx="3.5" fill="#E2E8F0"/>
      <!-- Scan bar -->
      <rect x="20" y="106" width="208" height="4" rx="2" fill="url(#scanBeam)"/>
      <!-- Floating Match Card -->
      <rect x="172" y="34" width="126" height="76" rx="14" fill="#0F172A"/>
      <text x="188" y="57" font-size="9.5" font-weight="600" fill="#94A3B8" font-family="Inter, sans-serif">ATS MATCH SCORE</text>
      <text x="188" y="88" font-size="29" font-weight="800" fill="#6EE7B7" font-family="Plus Jakarta Sans, sans-serif">88%</text>
      <path d="M258 84L268 72L278 78L287 64" stroke="#6EE7B7" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Floating Badge -->
      <rect x="184" y="136" width="114" height="46" rx="12" fill="#EEF2FF" stroke="#C7D2FE"/>
      <text x="198" y="156" font-size="9.5" font-weight="700" fill="#3730A3" font-family="Inter, sans-serif">✓ 5 Gaps Fixed</text>
      <text x="198" y="170" font-size="8.5" font-weight="500" fill="#475569" font-family="Inter, sans-serif">Interview Ready</text>
      <defs>
        <linearGradient id="scanBeam" x1="20" y1="108" x2="228" y2="108">
          <stop stop-color="#4F46E5" stop-opacity="0"/>
          <stop offset="0.5" stop-color="#4F46E5"/>
          <stop offset="1" stop-color="#10B981" stop-opacity="0"/>
        </linearGradient>
      </defs>
    </svg>
  </div>
</div>
"""
)

# --- 3-STEP STRIP ---
render_html(
    """
<div class="steps-grid">
  <div class="step-card">
    <div class="step-num">1</div>
    <div>
      <p class="step-title">Paste Resume &amp; JD</p>
      <p class="step-desc">Or tap “Load Sample” below to test the engine instantly.</p>
    </div>
  </div>
  <div class="step-card">
    <div class="step-num">2</div>
    <div>
      <p class="step-title">Free Visual Diagnosis</p>
      <p class="step-desc">Score gauge, matched &amp; missing keywords, and filter risks.</p>
    </div>
  </div>
  <div class="step-card">
    <div class="step-num">3</div>
    <div>
      <p class="step-title">Unlock Full Pack (₹99)</p>
      <p class="step-desc">Rewritten resume, cover letter, DM &amp; 10 STAR interview answers.</p>
    </div>
  </div>
</div>
"""
)

# --- WORKSPACE INPUTS ---
col_hdr, col_btn1, col_btn2 = st.columns([2.6, 1.15, 0.65])
with col_hdr:
    render_html(
        '<div class="ws-head">Start Your Free Scan</div>'
        '<p class="ws-sub">Paste plain text from both documents for the sharpest match analysis.</p>'
    )
with col_btn1:
    st.button("⚡ Load Sample Resume & JD", on_click=load_sample_data, use_container_width=True)
with col_btn2:
    st.button("Clear", on_click=clear_inputs, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    resume_text = st.text_area(
        "1. Your Current Resume",
        height=270,
        key="resume_input",
        placeholder="Paste your summary, work experience, skills, projects, and education here...",
    )
    st.caption(f"Length: {len(resume_text.strip())} characters (minimum 100)")
with c2:
    jd_text = st.text_area(
        "2. Target Job Description (JD)",
        height=270,
        key="jd_input",
        placeholder="Paste the complete job posting (responsibilities + skills + requirements)...",
    )
    st.caption(f"Length: {len(jd_text.strip())} characters (minimum 80)")

scans_left = max(0, MAX_FREE_SCANS - st.session_state["free_scan_count"])
scan_clicked = st.button("🔍 Run Free ATS Match Scan", type="primary", use_container_width=True)
if not is_unlocked:
    st.caption(f"Free scans remaining in this session: **{scans_left} of {MAX_FREE_SCANS}** • Processed live, never stored.")

if scan_clicked:
    if len(resume_text.strip()) < 100 or len(jd_text.strip()) < 80:
        st.warning("Please paste both your resume (100+ characters) and target JD (80+ characters), or click **Load Sample Resume & JD** above.")
    elif not is_unlocked and st.session_state["free_scan_count"] >= MAX_FREE_SCANS:
        st.warning(f"You have used all {MAX_FREE_SCANS} free preview scans in this session. Unlock your Pro Pass ({PRICE}) below for unlimited generation.")
    else:
        with st.spinner("Analyzing keywords, phrasing, and recruiter filter signals..."):
            free_prompt = f"""
Act as an enterprise Applicant Tracking System (ATS) parser and senior hiring manager.
Evaluate the Resume against the Job Description carefully and realistically.
Return ONLY valid JSON with this exact schema:
{{
  "score": integer from 0 to 100,
  "verdict_headline": "short 5-8 word headline",
  "verdict_summary": "2 crisp sentences explaining why this resume gets shortlisted or filtered out",
  "matched_keywords": ["up to 6 exact JD skills/terms already present"],
  "missing_keywords": ["5 to 7 high-impact JD keywords/skills missing or weak"],
  "rejection_risks": ["2 concrete 1-sentence risks explaining why an ATS or recruiter might pass"],
  "quick_win_tip": "1 actionable free improvement the candidate can apply in 5 minutes"
}}

RESUME:
{resume_text[:9000]}

JOB DESCRIPTION:
{jd_text[:9000]}
"""
            try:
                resp = client.models.generate_content(
                    model=MODEL_ID,
                    contents=free_prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.25,
                        response_mime_type="application/json",
                    ),
                )
                parsed = parse_json_safe(resp.text)
                if parsed and "score" in parsed:
                    st.session_state["free_report"] = parsed
                else:
                    st.session_state["free_report"] = {"raw_fallback": resp.text}
                st.session_state["free_scan_count"] += 1
            except Exception:
                st.error(
                    "Our AI analyzer is momentarily busy or reached a temporary limit. "
                    f"Please wait 15 seconds and retry, or contact **{SUPPORT_EMAIL}**."
                )

# --- DIAGNOSTIC RESULTS DASHBOARD ---
if "free_report" in st.session_state:
    report = st.session_state["free_report"]
    st.markdown("---")

    if "raw_fallback" in report:
        st.subheader("📊 Your Free ATS Diagnostic")
        st.markdown(report["raw_fallback"])
    else:
        score = int(report.get("score", 50))
        v_head = html.escape(str(report.get("verdict_headline", "ATS Match Review Complete")))
        v_sum = html.escape(str(report.get("verdict_summary", "")))
        quick_win = html.escape(str(report.get("quick_win_tip", "")))
        matched = report.get("matched_keywords", [])[:6]
        missing = report.get("missing_keywords", [])[:7]
        risks = report.get("rejection_risks", [])[:3]

        gauge_html = build_score_gauge_svg(score)
        render_html(
            f"""
<div class="score-panel">
  {gauge_html}
  <div>
    <h3 class="verdict-title">{v_head}</h3>
    <p class="verdict-body">{v_sum}</p>
    <div class="quick-win"><strong>💡 Quick Free Win:</strong> {quick_win}</div>
  </div>
</div>
"""
        )

        hit_pills = "".join(
            f'<span class="pill-hit">✓ {html.escape(str(k))}</span>' for k in matched
        ) or '<span style="font-size:13px;color:#64748B;">Few exact keyword matches detected.</span>'

        miss_pills = "".join(
            f'<span class="pill-miss">✕ {html.escape(str(k))}</span>' for k in missing
        ) or '<span style="font-size:13px;color:#065F46;">No major keyword gaps flagged!</span>'

        render_html(
            f"""
<div class="diag-grid">
  <div class="diag-card">
    <h4>✅ Keywords Already Working For You</h4>
    <div class="pill-wrap">{hit_pills}</div>
  </div>
  <div class="diag-card">
    <h4>⚠️ Missing High-Impact JD Keywords</h4>
    <div class="pill-wrap">{miss_pills}</div>
  </div>
</div>
"""
        )

        if risks:
            risk_blocks = "".join(
                f'<div class="risk-item"><strong>Risk {idx + 1}:</strong> {html.escape(str(r))}</div>'
                for idx, r in enumerate(risks)
            )
            render_html(
                f'<div class="diag-card" style="margin-bottom:8px;"><h4>🛡️ Recruiter &amp; ATS Filter Risks</h4>{risk_blocks}</div>'
            )

        st.caption("Know a friend applying for jobs right now? Share **ShortlistHQ** so they can run this free 10-second check before applying.")

    # --- PAYWALL OR UNLOCKED PRO STUDIO ---
    if not is_unlocked:
        render_html(
            f"""
<div class="paywall-box">
  <span class="pw-eyebrow">Complete Application Upgrade</span>
  <h2 class="pw-title">Fix Every Gap &amp; Walk Into Interviews Ready</h2>
  <p class="pw-sub">Unlock a tailored, ready-to-send pack built directly from your resume and this exact JD—in under 30 seconds.</p>
  <div class="preview-grid">
    <div class="preview-card">
      <p class="preview-head">📄 1. ATS-Rewritten Resume</p>
      <div class="blur-lines">
        • Spearheaded automated BI pipeline migrating legacy Excel tracking into cloud SQL models, reducing weekly prep by 40%...<br>
        • Partnered with Finance &amp; Product leaders to define KPI governance...
      </div>
      <span class="lock-tag">🔒 Locked</span>
    </div>
    <div class="preview-card">
      <p class="preview-head">✉️ 2. Cover Letter &amp; Cold DM</p>
      <div class="blur-lines">
        Hi [Hiring Manager], noticed your team is scaling analytics on Snowflake &amp; Power BI. In my recent role I built...<br>
        Would love to share a quick 2-minute overview...
      </div>
      <span class="lock-tag">🔒 Locked</span>
    </div>
    <div class="preview-card">
      <p class="preview-head">🎤 3. 10 STAR Interview Q&amp;As</p>
      <div class="blur-lines">
        Q1: Walk me through how you validated SQL migration discrepancies.<br>
        Situation: Legacy dashboard showed 6% drift... Action: Built automated Python checks...
      </div>
      <span class="lock-tag">🔒 Locked</span>
    </div>
  </div>
  <div class="price-anchor">
    <span class="price-big">{PRICE}</span>
    <span class="price-note">One-time pass &bull; No subscription &bull; Printable PDF/HTML + TXT download (resume writers typically charge ₹1,500–₹3,000)</span>
  </div>
</div>
"""
        )

        st.write("")
        pay_col, info_col = st.columns([1.4, 1])
        with pay_col:
            st.link_button(
                f"⚡ Unlock Full Pack via UPI / Card — {PRICE}",
                PAYMENT_URL,
                type="primary",
                use_container_width=True,
            )
            st.caption(
                f"By proceeding to payment ({PRICE}), you confirm that you have tested the free scan and agree that "
                "all sales are final once the Pro Unlock Code is displayed, except for duplicate billing or unresolvable technical non-delivery."
            )
        with info_col:
            with st.expander("🔓 Already paid? Enter code here", expanded=False):
                st.text_input(
                    "Paste your Pro Unlock Code",
                    type="password",
                    key="inline_code_input",
                    on_change=sync_from_inline,
                    placeholder="e.g. ATSPRO2026",
                )
                st.caption("Same code also works in the left sidebar menu.")

    else:
        render_html(
            """
<div class="unlocked-banner">
  <div><strong style="color:#065F46;font-size:15px;">🎉 Pro Access Unlocked!</strong>
    <span style="color:#334155;font-size:13.5px;margin-left:8px;">Click below to build your complete tailored application kit.</span>
  </div>
</div>
"""
        )
        if st.button("✨ Generate Full Resume, Cover Letter & 10 Interview Q&As", type="primary", use_container_width=True):
            with st.spinner("Crafting your ATS-optimized resume, cover letter, recruiter DM, and 10 STAR interview answers..."):
                pro_prompt = f"""
You are a senior executive resume writer and hiring manager. Using ONLY verified facts from the candidate's Resume and matching them honestly to the Job Description (NEVER invent employers, degrees, certifications, or fake metrics — insert brackets like [e.g., 15%] where a real number would strengthen a bullet), return ONLY valid JSON with these 3 Markdown string keys:

{{
  "optimized_resume": "Complete ATS-friendly Markdown resume rewritten with strong action verbs, clean sections, and natural integration of missing JD keywords.",
  "cover_letter_and_dm": "### Tailored Cover Letter\\nConcise 180-word cover letter.\\n\\n### LinkedIn / Email Cold Note\\nCrisp 60-word recruiter DM ready to paste.",
  "interview_qa": "10 likely technical and behavioral interview questions targeting the JD and resume gaps, each with a concise STAR-format sample answer."
}}

RESUME:
{resume_text[:9000]}

JOB DESCRIPTION:
{jd_text[:9000]}
"""
                try:
                    pro_resp = client.models.generate_content(
                        model=MODEL_ID,
                        contents=pro_prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.45,
                            response_mime_type="application/json",
                        ),
                    )
                    pro_parsed = parse_json_safe(pro_resp.text)
                    if pro_parsed and "optimized_resume" in pro_parsed:
                        st.session_state["pro_pack"] = pro_parsed
                    else:
                        st.session_state["pro_pack"] = {
                            "optimized_resume": pro_resp.text,
                            "cover_letter_and_dm": "",
                            "interview_qa": "",
                        }
                except Exception:
                    st.error(
                        "Report generation hit a temporary error. Please click Generate once more in 15 seconds. "
                        f"If it persists, email your Razorpay Payment ID to **{SUPPORT_EMAIL}** for priority manual delivery."
                    )

        if "pro_pack" in st.session_state:
            pack = st.session_state["pro_pack"]
            tab1, tab2, tab3 = st.tabs([
                "📄 Optimized Resume",
                "✉️ Cover Letter & DM",
                "🎤 10 Interview Q&As",
            ])
            with tab1:
                st.markdown(pack.get("optimized_resume", ""))
            with tab2:
                st.markdown(pack.get("cover_letter_and_dm", "Included in Section 1 tab."))
            with tab3:
                st.markdown(pack.get("interview_qa", "Included in Section 1 tab."))

            st.write("")
            dl1, dl2 = st.columns(2)
            with dl1:
                st.download_button(
                    label="⬇️ Download Printable Report (.html → Save as PDF)",
                    data=build_printable_html(pack),
                    file_name="ShortlistHQ_Application_Pack.html",
                    mime="text/html",
                    use_container_width=True,
                )
            with dl2:
                combined_txt = (
                    "=== 1. ATS-OPTIMIZED RESUME ===\n\n"
                    + pack.get("optimized_resume", "")
                    + "\n\n=== 2. COVER LETTER & RECRUITER DM ===\n\n"
                    + pack.get("cover_letter_and_dm", "")
                    + "\n\n=== 3. INTERVIEW Q&As ===\n\n"
                    + pack.get("interview_qa", "")
                )
                st.download_button(
                    label="⬇️ Download Plain Text (.txt)",
                    data=combined_txt,
                    file_name="ShortlistHQ_Application_Pack.txt",
                    mime="text/plain",
                    use_container_width=True,
                )

# --- EDUCATIONAL AUTHORITY SECTION ---
render_html(
    """
<h2 class="edu-section-title">How Enterprise ATS Screening Actually Works</h2>
<p class="edu-section-sub">Three rules every recruiter wishes applicants fixed before clicking Apply.</p>
<div class="edu-grid">
  <div class="edu-card">
    <div class="edu-icon">🔎</div>
    <h3 class="edu-title">Exact-Term Alignment</h3>
    <p class="edu-text">Many filters match literal tools and skills from the JD. Writing “Data Analysis” often misses searches looking specifically for “SQL”, “Python”, or “Power BI DAX”.</p>
  </div>
  <div class="edu-card">
    <div class="edu-icon">📈</div>
    <h3 class="edu-title">Impact Over Duties</h3>
    <p class="edu-text">Hiring managers skim for outcomes in ~6 seconds. Replace “Responsible for reporting” with <strong>Action Verb + Tool + Result</strong> (time saved, revenue, or accuracy).</p>
  </div>
  <div class="edu-card">
    <div class="edu-icon">🧱</div>
    <h3 class="edu-title">Parser-Safe Structure</h3>
    <p class="edu-text">Fancy multi-column graphic templates, skill progress bars, and text boxes frequently scramble text extraction. Clean single-column sections read cleanly every time.</p>
  </div>
</div>
"""
)

# --- COMPLIANCE & POLICY FOOTER (INDIAN E-COMMERCE & RAZORPAY ALIGNED) ---
st.markdown("---")
with st.expander("Terms of Service, Privacy, Refund Policy & Support"):
    st.markdown(
        f"""
        * **Service & Pricing:** Operated by **{BRAND_NAME}**. AI-assisted resume keyword analysis, rewrite suggestions, cover letter, and interview preparation report priced at **{PRICE} INR** (inclusive of applicable charges) per unlock pass. Outputs are advisory AI drafts designed to help applicants prepare stronger submissions and do not promise job interviews or hiring outcomes.
        * **Free Preview & Final Sale Policy:** Visitors are encouraged to test the tool using the free ATS diagnostic scan prior to purchase. Because digital AI compute and tailored outputs are delivered immediately upon code unlock, **all sales are final and non-refundable** once the Pro Unlock Code is issued, including for change of mind or subjective style preferences.
        * **Technical Non-Delivery & Duplicate Payments:** If you are charged twice for the same order or a verified technical error prevents report generation, email your Razorpay Payment ID to **{SUPPORT_EMAIL}** within 48 hours. We aim to deliver your generated report manually within 24 hours; if delivery remains impossible due to a system fault, a full refund will be initiated to your original payment method within **5–7 business days**.
        * **Privacy & Data Handling:** Resume and job description text submitted on this app are processed in real time solely to generate your report and are not permanently stored, sold, or shared with third parties.
        * **Customer Care & Grievance Desk:** **{SUPPORT_EMAIL}** | Response window: within 24–48 business hours | Pune, Maharashtra, India
        """
    )

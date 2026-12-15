import streamlit as st
from google import genai

st.set_page_config(
    page_title="ATS Resume & JD Match Optimizer",
    page_icon="🎯",
    layout="wide",
)

# --- CONFIGURATION ---
PAYMENT_URL = "https://rzp.io/l/YOUR_LINK_HERE"  # Replace in Step 6 with your Razorpay Payment Page URL
MODEL_ID = "gemini-2.5-flash"

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
VALID_CODE = st.secrets.get("PRO_UNLOCK_CODE", "ATSPRO2026").strip().upper()

# --- HEADER ---
st.title("🎯 ATS Resume & Job Description Optimizer")
st.caption("Check your real ATS match score in 10 seconds — then unlock a tailored, keyword-optimized rewrite.")

# --- SIDEBAR UNLOCK ---
with st.sidebar:
    st.header("🔓 Already Paid?")
    user_code = st.text_input("Enter your Pro Unlock Code", type="password").strip().upper()
    is_unlocked = bool(user_code and user_code == VALID_CODE)
    if is_unlocked:
        st.success("Pro Access Unlocked!")
    else:
        st.info("Run your free ATS score first, then grab your instant unlock code via UPI (₹199).")
        st.link_button("Get Pro Unlock Code (₹199) →", PAYMENT_URL, use_container_width=True)

# --- MAIN INPUTS ---
col1, col2 = st.columns(2)
with col1:
    resume_text = st.text_area(
        "1. Paste Your Current Resume Text",
        height=280,
        placeholder="Paste your full resume text here (experience, skills, projects, education)...",
    )
with col2:
    jd_text = st.text_area(
        "2. Paste Target Job Description (JD)",
        height=280,
        placeholder="Paste the complete job description you are applying for...",
    )

# --- STEP 1: FREE HOOK ---
if st.button("🔍 Run Free ATS Match Scan", type="primary", use_container_width=True):
    if len(resume_text.strip()) < 100 or len(jd_text.strip()) < 80:
        st.warning("Please paste both your resume and the target job description to run the scan.")
    else:
        with st.spinner("Scanning resume against ATS keywords..."):
            free_prompt = f"""
            Act as an enterprise Applicant Tracking System (ATS) parser and senior technical recruiter.
            Compare the Resume and Job Description below. Output ONLY concise Markdown with:
            1. **Estimated ATS Match Score:** XX / 100
            2. **Top 5 Missing High-Impact Keywords:** (bullet list)
            3. **2 Critical Rejection Risks:** (1-line each explaining why a recruiter/ATS might filter this out)

            RESUME:
            {resume_text[:8000]}

            JOB DESCRIPTION:
            {jd_text[:8000]}
            """
            response = client.models.generate_content(model=MODEL_ID, contents=free_prompt)
            st.session_state["free_report"] = response.text

if "free_report" in st.session_state:
    st.markdown("---")
    st.subheader("📊 Your Free ATS Diagnostic")
    st.markdown(st.session_state["free_report"])

    # --- STEP 2: PAYWALL OR UNLOCKED FULL PACK ---
    st.markdown("---")
    if not is_unlocked:
        st.warning("🔒 Your current resume is missing key JD terms. Unlock the complete tailored pack below:")
        st.markdown(
            """
            **What You Unlock Instantly for ₹199 (Inclusive of all charges):**
            * ✅ **Full ATS-Rewritten Resume** (quantified bullets + exact JD keywords integrated naturally)
            * ✅ **Tailored Cover Letter & Recruiter Cold Message** (ready to paste on LinkedIn/Email)
            * ✅ **10 Role-Specific Interview Questions & Sample Answers** based on your resume gaps
            """
        )
        st.link_button("⚡ Pay ₹199 via UPI & Get Instant Unlock Code", PAYMENT_URL, type="primary")
        st.caption("After payment, your unlock code appears immediately on the confirmation screen. Paste it in the left sidebar.")
    else:
        st.subheader("🚀 Pro Optimization Pack")
        if st.button("✨ Generate Full ATS Resume, Cover Letter & Interview Q&A", type="primary"):
            with st.spinner("Building your tailored resume, cover letter, and interview prep..."):
                pro_prompt = f"""
                You are an expert executive resume writer and hiring manager. Using the Resume and Job Description below, create three complete, ready-to-use sections in clean Markdown:

                ## 1. ATS-Optimized Rewritten Resume
                Rewrite the candidate's resume to maximize ATS match for this specific JD without fabricating experience. Use strong action verbs, quantified impact metrics, and weave in missing JD keywords naturally.

                ## 2. Tailored Cover Letter & LinkedIn Recruiter Note
                Provide a crisp 180-word cover letter AND a 60-word LinkedIn DM to send to the hiring manager.

                ## 3. Top 10 Likely Interview Questions & High-Scoring Answers
                List 10 technical/behavioral questions tailored to this JD and the candidate's background, with concise STAR-format sample answers.

                RESUME:
                {resume_text[:8000]}

                JOB DESCRIPTION:
                {jd_text[:8000]}
                """
                pro_response = client.models.generate_content(model=MODEL_ID, contents=pro_prompt)
                st.session_state["pro_pack"] = pro_response.text

        if "pro_pack" in st.session_state:
            st.markdown(st.session_state["pro_pack"])
            st.download_button(
                label="⬇️ Download Complete Pack (.md)",
                data=st.session_state["pro_pack"],
                file_name="ATS_Optimized_Application_Pack.md",
                mime="text/markdown",
            )

# --- COMPLIANCE & POLICY FOOTER (REQUIRED FOR RAZORPAY KYC) ---
st.markdown("---")
with st.expander("Terms, Privacy, Refund Policy & Contact"):
    st.markdown(
        """
        * **Service & Pricing:** Digital AI-powered resume optimization and interview preparation report priced at **₹199 INR** per unlock pass.
        * **Privacy Policy:** Pasted resume and job description text are processed solely in real time to generate your report and are not stored permanently or sold to third parties.
        * **Refund & Cancellation Policy:** Because digital AI outputs are delivered immediately upon code unlock, payments are non-refundable once the unlock code is issued. If a technical error prevents report generation after payment, email your Razorpay Payment ID within 48 hours for a full refund processed within 5–7 business days.
        * **Support Contact:** your.email@gmail.com | Pune, Maharashtra, India
        """
    )

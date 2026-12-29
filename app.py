import re

import streamlit as st

PDF_URL = ("https://nitkkr.ac.in/wp-content/uploads/2025/04/"
           "Central-Sector-Scheme-Of-Scholarships-For-College-And-University-Students.pdf")
CHOICES = {"Don't know": None, "Yes": True, "No": False}
SUGGESTIONS = ["How do I apply?", "Can a diploma student apply?",
               "What attendance is needed for renewal?"]

# Answers checked by hand against the guidelines: (pattern, answer, page)
VERIFIED = [
    (r"renew|attendance",
     "For renewal you need at least **50% marks** in the annual exam and **75% attendance**. "
     "Apply for renewal online on the National Scholarship Portal.", 2),
    (r"how (do|can|to|should).*appl|steps|procedure|application process|apply online|where.*apply",
     """**How to apply (online only)**

**You need:** an Android phone, internet, and a mobile number linked to Aadhaar.

**Tools**
- National Scholarship Portal: https://scholarships.gov.in
- **NSP OTR** and **AadhaarFaceRD** apps from Google Play
- DigiLocker (used to verify your certificates)

**Steps**
1. On the portal, start **One Time Registration (OTR)** and verify your mobile number.
2. Complete face authentication in the apps to get your 14-digit OTR number.
3. Log in with your OTR number and password.
4. Choose the PM-USP Central Sector Scholarship (CSSS).
5. Fill in your personal, study, income and bank details.
6. Upload the documents the form asks for, check everything and submit.
7. Ask your college to verify your application, and track its status on the portal.

**Keep ready (commonly needed, check the form):** Aadhaar, Class XII marksheet, income certificate, admission proof and a bank account in your own name.

**Last date for 2026-27:** 31 December 2026. Confirm it on the portal.""", 3),
    (r"diploma",
     "**No.** Diploma courses are not covered. You must be in a regular degree course.", 2),
    (r"distance|correspondence",
     "**No.** Distance and correspondence courses are not covered.", 2),
    (r"income",
     "Gross family income must be **up to Rs. 4.5 lakh a year**.", 2),
    (r"percentile|minimum marks|cut.?off",
     "You must be **above the 80th percentile** in your stream in your board's Class XII exam. "
     "This is a percentile, not a percentage of marks.", 2),
    (r"(other|another|state) scholarship|fee waiver",
     "**No.** You cannot hold another scholarship, fee waiver or reimbursement scheme with it.", 2),
]


def pdf_link(page):
    return f"\n\n📄 [Open the guidelines, page {page}]({PDF_URL}#page={page})"


def is_personal(text):
    return bool(re.search(r"\b(i|my|i'm|i’m)\b", text) and re.search(
        r"eligib|qualif|\d|income is|marks|diploma|distance|receiving|getting", text))


def chat_verdict(text):
    """Read the student's details from the message and apply the rules."""
    p = re.search(r"(\d+(?:\.\d+)?)\s*(?:st|nd|rd|th)?\s*percentile", text)
    m = re.search(r"income\D{0,25}?(\d[\d,]*(?:\.\d+)?)\s*(lakh)?", text)
    income = None
    if m:
        income = float(m.group(1).replace(",", "")) * (100000 if m.group(2) else 1)

    course = None
    if re.search(r"diploma|distance|correspondence", text):
        course = False
    elif re.search(r"regular\s+(degree|b\.?\s?(tech|com|sc|a)\b)", text):
        course = True

    college = None
    if re.search(r"not (a )?recogni|unrecogni", text):
        college = False
    elif re.search(r"recogni[sz]ed", text):
        college = True

    no_other = None
    if re.search(r"(without|not) (receiving|getting)|no other scholarship", text):
        no_other = True
    elif re.search(r"(receiving|getting|have) .{0,30}scholarship", text):
        no_other = False

    checks = {
        "above the 80th percentile": float(p.group(1)) > 80 if p else None,
        "family income up to Rs. 4.5 lakh": income <= 450000 if income is not None else None,
        "regular degree course": course,
        "recognised college": college,
        "no other scholarship": no_other,
    }
    failed = [rule for rule, ok in checks.items() if ok is False]
    missing = [rule for rule, ok in checks.items() if ok is None]
    if failed:
        answer = "**Likely not eligible.** Rule not met: " + ", ".join(failed) + "."
    elif missing:
        answer = ("**Unclear.** I still need to know about: " + ", ".join(missing) +
                  ". Please put all your details in one message.")
    else:
        answer = "**Likely eligible.** You meet the main conditions. This does not guarantee an award."
    return answer + pdf_link(2)


def respond(question):
    text = question.lower()
    if is_personal(text):
        return chat_verdict(text)
    for pattern, answer, page in VERIFIED:
        if re.search(pattern, text):
            return answer + pdf_link(page)
    return ("This lite version answers common questions only. Try asking about applying, "
            "renewal, income, percentile or diploma courses." + pdf_link(1))


def eligibility_page():
    st.title("Eligibility check")
    percentile = st.number_input("Class XII percentile (not marks)", 0.0, 100.0, value=None)
    income = st.number_input("Annual family income (Rs.)", min_value=0, value=None, step=10000)
    regular = CHOICES[st.selectbox("Regular degree course (not diploma or distance)?", CHOICES)]
    recognised = CHOICES[st.selectbox("Is your college recognised?", CHOICES)]
    other = CHOICES[st.selectbox("Any other scholarship or fee waiver?", CHOICES)]
    if not st.button("Check", type="primary"):
        return
    checks = {
        "Above the 80th percentile": None if percentile is None else percentile > 80,
        "Family income up to Rs. 4.5 lakh": None if income is None else income <= 450000,
        "Regular degree course": regular,
        "Recognised college": recognised,
        "No other scholarship or fee waiver": None if other is None else not other,
    }
    if False in checks.values():
        st.error("Likely not eligible")
    elif None in checks.values():
        st.warning("Unclear: some details are missing")
    else:
        st.success("Likely eligible")
    for rule, passed in checks.items():
        st.write({True: "✅", False: "❌", None: "❔"}[passed], rule)
    st.markdown(pdf_link(2))


def chat_page():
    st.title("🎓 ScholarMate")
    st.caption("Ask about the PM-USP Central Sector Scholarship. Lite version. Unofficial student project.")
    history = st.session_state.setdefault("messages", [])
    typed = st.chat_input("Ask about the scholarship")
    clicked = None
    if not history:
        for column, suggestion in zip(st.columns(3), SUGGESTIONS):
            if column.button(suggestion, use_container_width=True):
                clicked = suggestion
    question = typed or clicked
    for message in history:
        st.chat_message(message["role"]).markdown(message["content"])
    if question:
        st.chat_message("user").markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Checking..."):
                answer = respond(question)
            st.markdown(answer)
        history.extend([{"role": "user", "content": question},
                        {"role": "assistant", "content": answer}])


st.set_page_config(page_title="ScholarMate", page_icon="🎓")
with st.sidebar:
    page = st.radio("Menu", ["Chat", "Eligibility check"])
    if st.button("➕ New chat", use_container_width=True):
        st.session_state.messages = []
    st.markdown(f"📄 [Scholarship guidelines (PDF)]({PDF_URL})")
    st.caption("Copy hosted by NIT Kurukshetra.")

if page == "Chat":
    chat_page()
else:
    eligibility_page()

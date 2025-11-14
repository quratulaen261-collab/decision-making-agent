import streamlit as st
import json
import re
from email.message import EmailMessage
import smtplib
import os

st.set_page_config(page_title="AI Lead Classification Agent", layout="centered")
st.title("AI Lead Classification & Auto Decision Agent")
st.write("Upload leads or enter manually. Agent will classify & decide next actions.")

def classify_lead(message):
    msg = message.lower()

    high_words = ["buy", "purchase", "order", "interested", "pricing", "quote", "contract", "urgent"]
    medium_words = ["maybe", "thinking", "considering", "demo", "trial", "info"]
    low_words = ["question", "support", "help", "feedback"]

    score = 0
    for w in high_words:
        if w in msg:
            score += 2
    for w in medium_words:
        if w in msg:
            score += 1
    for w in low_words:
        if w in msg:
            score -= 1

    if score >= 2:
        label = "high"
    elif score == 1:
        label = "medium"
    else:
        label = "low"

    intent = "purchase" if score >= 2 else "info_request"

    return label, intent, {"score": score}


def send_email(to_email, subject, body):
    SMTP_HOST = st.secrets.get("SMTP_HOST", "")
    SMTP_PORT = st.secrets.get("SMTP_PORT", 587)
    SMTP_USER = st.secrets.get("SMTP_USER", "")
    SMTP_PASS = st.secrets.get("SMTP_PASS", "")

    if not SMTP_HOST or not SMTP_USER or not SMTP_PASS:
        return "Email not sent (SMTP not configured)"

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = SMTP_USER
        msg["To"] = to_email
        msg.set_content(body)

        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
        server.quit()

        return "Email Sent"
    except Exception as e:
        return f"Failed: {e}"


def auto_reply_template(label, name):
    if label == "high":
        return f"""
Hi {name},

Thanks for your interest! 
We’d love to assist you with the purchase. 
Can we book a call today?

Best,
Sales Team
"""
    elif label == "medium":
        return f"""
Hi {name},

Thanks for contacting us.
We can share details or arrange a short demo. 
Which do you prefer?

– Sales Team
"""
    else:
        return f"""
Hi {name},

Thanks for reaching out! 
We received your message and will get back soon.

– Support Team
"""

st.subheader("Enter Lead Information")

name = st.text_input("Customer Name")
email = st.text_input("Customer Email")
message = st.text_area("Customer Message")

btn = st.button("Process Lead")

if btn:
    if not message.strip():
        st.error("Please enter a message.")
    else:
        label, intent, info = classify_lead(message)

        st.success("Lead processed successfully!")

        st.write("### Classification Results")
        st.info(f"**Lead Type:** {label.upper()}\n\n**Intent:** {intent}")

        reply_text = auto_reply_template(label, name or "Customer")
        st.write("### ✉ Auto-Reply Message")
        st.code(reply_text)

        if email:
            send = st.button("Send Auto-Reply Email")
            if send:
                result = send_email(email, "Thanks for contacting us", reply_text)
                st.write(result)

        # Save lead to simple text “database”
        with open("leads_history.txt", "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "name": name,
                "email": email,
                "message": message,
                "classification": label,
                "intent": intent
            }) + "\n")

        st.success("Lead saved to `leads_history.txt`")

st.subheader("Lead History")

if os.path.exists("leads_history.txt"):
    with open("leads_history.txt", "r", encoding="utf-8") as f:
        lines = f.readlines()
        for i, entry in enumerate(lines[-10:][::-1]):
            lead = json.loads(entry)
            st.write(f"**{i+1}. {lead['name']} | {lead['classification']} lead**")
            st.write(f"- Email: {lead['email']}")
            st.write(f"- Message: {lead['message']}")
            st.write("---")
else:
    st.info("No leads saved yet.")

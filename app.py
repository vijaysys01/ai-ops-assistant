import os
import requests
import streamlit as st
from dotenv import load_dotenv

# 1. Load environment variables (including MANAGER_PIN)
load_dotenv()
API_BASE_URL = "http://127.0.0.1:8000"
N8N_WEBHOOK_URL = "http://localhost:5678/webhook/submit-complaint"
MANAGER_PIN = os.getenv("MANAGER_PIN")

st.set_page_config(page_title="AI Business Operations Assistant", layout="wide")
st.markdown(
    """
    <style>
    [data-testid="stHeaderActionElements"] {
        display: none;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("AI-Powered Business Operations Assistant")

# 2. Initialize session state variables for chat memory and manager authentication
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "manager_authenticated" not in st.session_state:
    st.session_state.manager_authenticated = False

# 3. Sidebar: Live FastAPI Backend Health Check & Session Controls
with st.sidebar:
    st.header("System Status")
    try:
        health = requests.get(f"{API_BASE_URL}/", timeout=2).json()
        st.success(f"FastAPI Backend: {health.get('status', 'online').upper()}")
    except Exception:
        st.error("FastAPI Backend: OFFLINE (Run: python -m uvicorn server:app --reload)")

    if st.button("Clear Policy Chat History", use_container_width=True):
        st.session_state.chat_history = []
        st.rerun()

    if st.session_state.manager_authenticated:
        if st.button("Lock Manager Console", use_container_width=True):
            st.session_state.manager_authenticated = False
            st.rerun()

# 4. Two Role-Separated Tabs
tab_user, tab_manager = st.tabs([
    "Customer & Employee Portal (Ask policy + Ticket Intake)",
    "Manager Operations Console (Restricted)"
])

# =====================================================================
# TAB 1: USER PORTAL — Policy Q&A Chat + Submit Support Complaint
# =====================================================================
with tab_user:
    col_chat, col_ticket = st.columns([3, 2], gap="large")

    # Left: Self-Service Policy & SOP Assistant (POST /ask-policy)
    with col_chat:
        st.subheader("Self-Service Policy & SOP Assistant")
        st.caption("Ask questions about refunds, SLAs, escalations, and company policies.")

        chat_container = st.container(height=400)
        with chat_container:
            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        if user_question := st.chat_input("Ask a policy or SOP question..."):
            st.session_state.chat_history.append({"role": "user", "content": user_question})
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(user_question)

                with st.chat_message("assistant"):
                    with st.spinner("Searching company documents..."):
                        try:
                            res = requests.post(
                                f"{API_BASE_URL}/ask-policy",
                                json={"question": user_question},
                                timeout=30
                            )
                            res.raise_for_status()
                            answer = res.json().get("answer", "No response returned.")
                        except Exception as e:
                            answer = f"Error connecting to `/ask-policy`: {e}"

                        st.markdown(answer)
                        st.session_state.chat_history.append({"role": "assistant", "content": answer})

    # Right: Customer / Employee Complaint Submission (POST /analyze-ticket)
    with col_ticket:
        st.subheader("Submit a Support Complaint")
        st.caption("Need hands-on help? Submit an issue for AI triage and routing.")

        with st.form("user_complaint_form", clear_on_submit=True):
            complaint_text = st.text_area(
                "Describe your issue:",
                height=180,
                placeholder="e.g., Our enterprise payment gateway is down and blocking customer checkouts!"
            )
            submitted = st.form_submit_button("Submit Complaint", use_container_width=True)

            if submitted:
                if not complaint_text.strip():
                    st.warning("Please enter your complaint details before submitting.")
                else:
                    with st.spinner("Sending complaint to n8n automation pipeline..."):
                        try:
                            resp = requests.post(
                                N8N_WEBHOOK_URL,
                                json={"complaint_text": complaint_text},
                                timeout=30
                            )
                            resp.raise_for_status()
                            st.success("Complaint submitted !")
                            st.info(
                                "Thank you! Your support request has been received and logged."
                                "Our operations team will review it shortly."
                            )
                        except Exception as e:
                            st.error(f"Failed to trigger n8n Webhook: {e}")

# =====================================================================
# TAB 2: MANAGER OPERATIONS CONSOLE (PIN-Protected RBAC Gate)
# =====================================================================
with tab_manager:
    if not st.session_state.manager_authenticated:
        st.subheader("Manager Authentication Required")
        st.info("Internal ticket records and status controls are restricted to authorized operations managers.")

        with st.form("manager_login_form"):
            entered_pin = st.text_input("Enter Manager Access PIN:", type="password")
            login_btn = st.form_submit_button("Unlock Operations Console")

            if login_btn:
                if entered_pin == MANAGER_PIN:
                    st.session_state.manager_authenticated = True
                    st.rerun()
                    
                else:
                    st.error("Invalid Manager PIN. Access denied.")
    else:
        st.subheader("Live Operations Ticket Board",anchor=False)
        if st.button("Refresh Live Board"):
            st.rerun()
    
        f1, f2 = st.columns(2)
        with f1:
            status_filter = st.selectbox("Filter by Status", ["All", "Open", "Escalated", "Resolved", "Rejected"])
        with f2:
            urgency_filter = st.selectbox("Filter by Urgency", ["All", "High", "Medium", "Low"])

        params = {}
        if status_filter != "All":
            params["status"] = status_filter
        if urgency_filter != "All":
            params["urgency"] = urgency_filter

        try:
            tickets_resp = requests.get(f"{API_BASE_URL}/tickets", params=params, timeout=10).json()
            tickets = tickets_resp.get("tickets", [])

            m1, m2, m3 = st.columns(3)
            m1.metric("Matching Tickets", len(tickets))
            m2.metric("High Urgency", sum(1 for t in tickets if t["urgency"] == "High"))
            m3.metric("Immediate Escalations", sum(1 for t in tickets if t["requires_immediate_escalation"]))

            if tickets:
                st.dataframe(tickets, use_container_width=True, hide_index=True)

                st.markdown("**Update Ticket Status**")
                u1, u2, u3 = st.columns([1, 2, 1])
                with u1:
                    selected_id = st.selectbox("Ticket ID", [t["id"] for t in tickets])
                with u2:
                    new_status = st.selectbox("New Status", ["Open", "Escalated", "Resolved", "Rejected"])
                with u3:
                    st.write("")
                    st.write("")
                    if st.button("Update Status", use_container_width=True):
                        patch_resp = requests.patch(
                            f"{API_BASE_URL}/tickets/{selected_id}",
                            json={"status": new_status},
                            timeout=10
                        )
                        if patch_resp.status_code == 200:
                            st.toast(f"Ticket #{selected_id} updated to {new_status}")
                            st.rerun()
            else:
                st.info("No tickets match the selected filters.")
        except Exception as e:
            st.error(f"Could not fetch tickets from FastAPI: {e}")
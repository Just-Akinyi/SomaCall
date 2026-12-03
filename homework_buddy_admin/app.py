import os
from datetime import datetime
import pandas as pd
import streamlit as st
from supabase_db import public_client, user_client, is_admin, fetch_rows

st.set_page_config(page_title="Homework Buddy Admin", page_icon="📚", layout="wide")
st.title("📚 Homework Buddy")
st.caption("Admin dashboard · Kenyan AI homework tutor")

try:
    anon = public_client()
except Exception as exc:
    st.error(str(exc))
    st.stop()

if "access_token" not in st.session_state:
    st.session_state.access_token = None
if "user_id" not in st.session_state:
    st.session_state.user_id = None

if not st.session_state.access_token:
    st.subheader("Admin sign in")
    with st.form("login"):
        email = st.text_input("Admin email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", use_container_width=True)
    if submitted:
        try:
            auth = anon.auth.sign_in_with_password({"email": email, "password": password})
            st.session_state.access_token = auth.session.access_token
            st.session_state.user_id = auth.user.id
            st.rerun()
        except Exception:
            st.error("Sign-in failed. Check your credentials and Supabase Auth setup.")
    st.info("Create admin accounts in Supabase Auth, then add their user UUIDs to public.admin_users. See README.md.")
    st.stop()

client = user_client(st.session_state.access_token)
try:
    if not is_admin(client, st.session_state.user_id):
        st.error("This account is not authorised as an administrator.")
        if st.button("Sign out"):
            st.session_state.access_token = None
            st.session_state.user_id = None
            st.rerun()
        st.stop()
    calls_data = fetch_rows(client, "call_logs")
    events_data = fetch_rows(client, "tutor_events", 200)
    learners_data = fetch_rows(client, "learners")
except Exception as exc:
    st.error(f"Could not load dashboard data: {exc}")
    st.stop()

calls = pd.DataFrame(calls_data)
events = pd.DataFrame(events_data)
learners = pd.DataFrame(learners_data)
if not calls.empty:
    calls["started_at"] = pd.to_datetime(calls.get("started_at"), errors="coerce", utc=True)
    calls["duration_seconds"] = pd.to_numeric(calls.get("duration_seconds", 0), errors="coerce").fillna(0)
    calls["phone_number"] = calls.get("phone_number", pd.Series(dtype=str)).fillna("Unknown")
    calls["status"] = calls.get("status", pd.Series(dtype=str)).fillna("unknown")

with st.sidebar:
    st.header("Administration")
    page = st.radio("Navigate", ["Overview", "Call activity", "Learners", "System health"])
    st.caption("Data source: Supabase PostgreSQL")
    if st.button("Refresh dashboard", use_container_width=True):
        st.rerun()
    if st.button("Sign out", use_container_width=True):
        st.session_state.access_token = None
        st.session_state.user_id = None
        st.rerun()

today = datetime.now().date()
today_calls = calls[calls.started_at.dt.date == today] if not calls.empty else pd.DataFrame()
completed = calls[calls.status.str.lower().isin(["completed", "finished", "success"])] if not calls.empty else pd.DataFrame()
total_minutes = int(calls.duration_seconds.sum() // 60) if not calls.empty else 0

if page == "Overview":
    st.subheader("Service overview")
    a, b, c, d = st.columns(4)
    a.metric("Total calls", len(calls)); b.metric("Calls today", len(today_calls))
    c.metric("Completed calls", len(completed)); d.metric("Talk time", f"{total_minutes} min")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Call volume")
        if not calls.empty:
            daily = calls.dropna(subset=["started_at"]).assign(day=lambda x: x.started_at.dt.date).groupby("day").size()
            st.line_chart(daily)
        else: st.info("No calls recorded yet. Connect your LiveKit agent to start seeing activity.")
    with right:
        st.markdown("#### Call outcomes")
        if not calls.empty: st.bar_chart(calls.status.value_counts())
        else: st.info("Call outcomes will appear here.")
    st.markdown("#### Recent calls")
    if calls.empty: st.info("No call data yet.")
    else: st.dataframe(calls.head(10), use_container_width=True, hide_index=True)
elif page == "Call activity":
    st.subheader("Call activity")
    if calls.empty: st.info("No calls recorded yet.")
    else:
        x, y = st.columns(2)
        status = x.selectbox("Status", ["All"] + sorted(calls.status.astype(str).unique().tolist()))
        direction = y.selectbox("Direction", ["All"] + sorted(calls.direction.fillna("unknown").astype(str).unique().tolist()))
        view = calls.copy()
        if status != "All": view = view[view.status == status]
        if direction != "All": view = view[view.direction == direction]
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.download_button("Export call logs as CSV", view.to_csv(index=False), "homework_buddy_calls.csv", "text/csv")
elif page == "Learners":
    st.subheader("Learners")
    if learners.empty: st.info("No learner profiles created yet. Learner records can be added as registration is implemented.")
    else: st.dataframe(learners, use_container_width=True, hide_index=True)
    if not calls.empty:
        st.markdown("#### Activity by phone number")
        summary = calls.groupby("phone_number", dropna=False).agg(calls=("call_id", "count"), minutes=("duration_seconds", lambda s: round(s.sum()/60, 1)), last_call=("started_at", "max")).reset_index()
        st.dataframe(summary, use_container_width=True, hide_index=True)
else:
    st.subheader("System health")
    st.write("Database: Supabase PostgreSQL")
    st.write("Call records:", len(calls), "· Event records:", len(events))
    if events.empty: st.info("No agent events recorded yet.")
    else: st.dataframe(events, use_container_width=True, hide_index=True)

st.divider()
st.caption("Homework Buddy · Supabase-connected dashboard. Keep service-role credentials out of the browser and source control.")

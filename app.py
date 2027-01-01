import streamlit as st
import asyncio
import pandas as pd
import json
import os
import plotly.express as px
from datetime import datetime
from scraper import run_full_sync, load_db
from summarizer import generate_swot_analysis, answer_compliance_query, verify_document_draft, generate_briefing
from emailer import send_email

st.set_page_config(page_title="ReguShield AI", layout="wide", page_icon="🛡️")

# ---- CSS Styles ----
st.markdown("""
<style>
    :root { --dark-bg: #0B0F19; --card-bg: #111827; --border: #1F2937; }
    .stApp { background-color: var(--dark-bg); color: #F9FAFB; }
    .hero-banner { padding: 2rem; background: linear-gradient(135deg, #0F172A, #1E293B); border-radius: 12px; margin-bottom: 1rem; border: 1px solid var(--border); }
    .kpi-card { background: var(--card-bg); border: 1px solid var(--border); padding: 1.5rem; border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

# ---- Sidebar ----
st.sidebar.title("🛡️ ReguShield Controls")

authority_filter = st.sidebar.multiselect("Authority Filter", ["RBI", "SEBI", "MeitY", "MCA", "CBIC", "Tech"])

if st.sidebar.button("🔄 Sync Live Regulatory Feeds"):
    with st.spinner("Syncing and Generating Briefing..."):
        results = asyncio.run(run_full_sync())
        db = load_db()
        articles = sorted(db, key=lambda x: x.get('date', '0000-00-00'), reverse=True)[:15]
        generate_briefing(articles)
        st.session_state['sync_logs'] = results['logs']
        st.success("Sync and Briefing complete!")

if st.sidebar.button("📧 Dispatch Briefing via Gmail"):
    if os.path.exists("briefing.html"):
        with open("briefing.html", "r", encoding="utf-8") as f:
            html = f.read()
        if send_email(html, is_already_html=True):
            st.sidebar.success("Briefing sent!")
        else:
            st.sidebar.error("Failed to send email.")
    else:
        st.sidebar.warning("No briefing.html found. Run sync first.")

# ---- Header ----
st.markdown('<div class="hero-banner"><h1>🛡️ ReguShield AI Dashboard</h1><p>Real-time regulatory tracking and automated compliance analysis.</p></div>', unsafe_allow_html=True)

db = load_db()
total_records = len(db)
active_authorities = len(set(d.get('authority') for d in db))
latest_sync = db[0].get('scraped_at', 'N/A') if db else 'N/A'

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Records", total_records)
col2.metric("Active Authorities", active_authorities)
col3.metric("Latest Sync Date", latest_sync[:10] if latest_sync != 'N/A' else 'N/A')
col4.metric("Gateway Status", "Online")

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["📄 Executive Briefing", "📊 Visual SWOT & Analytics", "🛡️ ReguShield Library & Compliance", "⚙️ Pipeline & Logs"])

with tab1:
    st.subheader("Executive Briefing")
    
    reports_dir = 'reports'
    if os.path.exists(reports_dir):
        report_files = sorted([f for f in os.listdir(reports_dir) if f.endswith('.html')], reverse=True)
        if report_files:
            selected_report = st.selectbox("Select Report Date", report_files)
            report_path = os.path.join(reports_dir, selected_report)
            with open(report_path, "r", encoding="utf-8") as f:
                report_html = f.read()
            
            st.components.v1.html(report_html, height=1400, scrolling=True)
            
            st.download_button("⬇️ Download HTML", report_html, file_name=selected_report, mime="text/html")
        else:
            st.info("No reports found in archive.")
    
    if st.button("✨ Generate Today's Fresh Briefing"):
        with st.spinner("Generating..."):
            articles = sorted(db, key=lambda x: x.get('date', '0000-00-00'), reverse=True)[:15]
            generate_briefing(articles)
            st.success("Briefing updated!")
            st.rerun()

with tab2:
    st.subheader("SWOT Matrix & Analytics")
    if db:
        df = pd.DataFrame(db)
        if authority_filter:
            df = df[df['authority'].isin(authority_filter)]
            
        col_swot, col_chart = st.columns([1, 1])
        with col_swot:
            swot = generate_swot_analysis(df.to_dict('records')[:10], "Selected Portfolio")
            st.json(swot)
        
        with col_chart:
            fig = px.pie(df, names='authority', title="Record Distribution by Authority", hole=0.4)
            st.plotly_chart(fig, use_container_width=True)
            
            fig2 = px.histogram(df, x='date', title="Records Timeline", color='authority')
            st.plotly_chart(fig2, use_container_width=True)

with tab3:
    st.subheader("ReguShield Library")
    if db:
        df = pd.DataFrame(db)
        if authority_filter:
            df = df[df['authority'].isin(authority_filter)]
        st.dataframe(df[['date', 'authority', 'title', 'url']], use_container_width=True)
        
    st.subheader("Compliance Q&A Assistant")
    query = st.text_input("Ask a compliance question:")
    if query:
        st.write(answer_compliance_query(query, db))
    
    st.subheader("PDF/TXT Draft Verifier")
    draft = st.text_area("Paste document text for audit:")
    if st.button("Run Audit"):
        st.write(verify_document_draft(draft, db))

with tab4:
    st.subheader("Pipeline & Logs")
    if 'sync_logs' in st.session_state:
        st.write(st.session_state['sync_logs'])
    
    if os.path.exists('reports'):
        st.write(f"Archive Count: {len(os.listdir('reports'))} briefings")
    
    st.write("Endpoint Status: FreeLLMAPI @ http://127.0.0.1:31415/v1")

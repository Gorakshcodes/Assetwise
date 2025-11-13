import streamlit as st
import os
from modules.ai_assistant import AIAssistant
from modules.dashboard import Dashboard
from modules.enhanced_fmea_generator import EnhancedFMEAGenerator
from modules.rcm_generator import RCMGenerator
from modules.criticality_analysis import CriticalityAnalysis
from modules.pm_optimization import PMOptimization
from modules.bad_actor_analysis import BadActorAnalysis
from modules.rca_analysis import RCAAnalysis
from modules.excel_handler import ExcelHandler
from modules.sap_integration import SAPIntegration
from modules.project_reliability_support import ProjectReliabilitySupport
from modules.landing_page import render_landing_page
from modules.auth import is_authenticated, get_current_user, AuthenticationManager
from utils.database import DatabaseManager
from utils.email_sender import get_email_sender
from database.init_db import initialize_database

# Initialize database on startup
@st.cache_resource
def init_app():
    """Initialize database and return database manager"""
    db_manager = DatabaseManager()
    initialize_database(db_manager)
    return db_manager

def main():
    st.set_page_config(
        page_title="APM-AI - Asset Performance Management",
        page_icon="⚙️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize database
    db_manager = init_app()
    
    # Check authentication status
    if not is_authenticated():
        # Show landing page with login/registration
        render_landing_page()
        return
    
    # User is authenticated - show main application
    current_user = get_current_user()
    
    # Initialize AI Assistant
    ai_assistant = AIAssistant()
    
    # Sidebar navigation
    st.sidebar.title("APM-AI Platform")
    st.sidebar.markdown("---")
    
    # User info in sidebar
    if current_user:
        st.sidebar.markdown(f"👤 **{current_user.get('full_name', 'User')}**")
        st.sidebar.markdown(f"📧 {current_user.get('email', '')}")
    st.sidebar.markdown("---")
    
    # Main navigation menu
    page = st.sidebar.selectbox(
        "Navigation",
        [
            "🏠 Dashboard",
            "🤖 AI Assistant",
            "🔧 Reliabot (Reliability Expert)",
            "🏗️ Project Reliability Support",
            "⚠️ FMEA Generator",
            "🔧 RCM Generator",
            "🔍 Equipment Criticality",
            "🔧 PM Optimization", 
            "📊 Bad Actor Analysis",
            "🔬 Root Cause Analysis",
            "📁 Data Management",
            "🔗 SAP Integration",
            "📈 Reports & Analytics"
        ]
    )
    
    # Logout button
    st.sidebar.markdown("---")
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        email_sender = get_email_sender()
        auth_manager = AuthenticationManager(email_sender=email_sender)
        auth_manager.logout_user()
        st.rerun()
    
    # Main content area
    if page == "🏠 Dashboard":
        dashboard = Dashboard(db_manager)
        dashboard.render()
        
    elif page == "🔧 Reliabot (Reliability Expert)":
        st.title("🔧 Reliabot - Reliability Expert Assistant")
        st.markdown("### Chat with Reliabot, your specialized reliability engineering assistant")
        
        if ai_assistant.reliabot_enabled:
            st.success("✅ Reliabot is online and ready to help with reliability engineering questions")
        else:
            st.warning("⚠️ Reliabot is not available. Please check OpenAI API connection.")
            
        # Reliabot chat interface
        if "reliabot_messages" not in st.session_state:
            st.session_state.reliabot_messages = []
        if "reliabot_thread_id" not in st.session_state:
            st.session_state.reliabot_thread_id = None
            
        # Display chat messages
        for message in st.session_state.reliabot_messages:
            with st.chat_message(message["role"]):
                if message["role"] == "assistant":
                    # Always use mathematical rendering for assistant messages to handle formulas
                    ai_assistant._render_mathematical_response(message["content"])
                else:
                    st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("Ask Reliabot about reliability engineering..."):
            # Add user message to chat
            st.session_state.reliabot_messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Get response from Reliabot
            with st.chat_message("assistant"):
                if ai_assistant.reliabot_enabled:
                    with st.spinner("Reliabot is thinking..."):
                        result = ai_assistant.chat_with_reliabot(
                            prompt, 
                            st.session_state.reliabot_thread_id if st.session_state.reliabot_thread_id else ""
                        )
                        
                        if result["error"]:
                            response = f"❌ Error: {result['error']}"
                            st.markdown(response)
                            st.session_state.reliabot_messages.append({"role": "assistant", "content": response})
                        else:
                            response = result["response"]
                            st.session_state.reliabot_thread_id = result["thread_id"]
                            # Use mathematical rendering for proper formula display
                            ai_assistant._render_mathematical_response(response)
                            st.session_state.reliabot_messages.append({"role": "assistant", "content": response, "rendered": True})
                else:
                    response = "❌ Reliabot is not available. Please check the OpenAI API connection."
                    st.markdown(response)
                    st.session_state.reliabot_messages.append({"role": "assistant", "content": response})
        
        # Clear conversation button
        if st.button("🗑️ Clear Conversation"):
            st.session_state.reliabot_messages = []
            st.session_state.reliabot_thread_id = None
            st.rerun()
    
    elif page == "🏗️ Project Reliability Support":
        project_support = ProjectReliabilitySupport(db_manager, ai_assistant)
        project_support.render()
    
    elif page == "🤖 AI Assistant":
        st.title("AI Assistant")
        st.markdown("### Ask me anything about asset performance management")
        
        # Chat interface
        if "messages" not in st.session_state:
            st.session_state.messages = []
            
        # Display chat messages
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("How can I help with your APM analysis?"):
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            with st.chat_message("user"):
                st.markdown(prompt)
                
            with st.chat_message("assistant"):
                with st.spinner("Analyzing..."):
                    response = ai_assistant.process_query(prompt, db_manager)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
    
    elif page == "⚠️ FMEA Generator":
        fmea_gen = EnhancedFMEAGenerator(db_manager, ai_assistant)
        fmea_gen.render()
    
    elif page == "🔧 RCM Generator":
        rcm_gen = RCMGenerator(db_manager, ai_assistant)
        rcm_gen.render()
        
    elif page == "🔍 Equipment Criticality":
        criticality = CriticalityAnalysis(db_manager, ai_assistant)
        criticality.render()
        
    elif page == "🔧 PM Optimization":
        pm_opt = PMOptimization(db_manager, ai_assistant)
        pm_opt.render()
        
    elif page == "📊 Bad Actor Analysis":
        bad_actor = BadActorAnalysis(db_manager, ai_assistant)
        bad_actor.render()
        
    elif page == "🔬 Root Cause Analysis":
        rca = RCAAnalysis(db_manager, ai_assistant)
        rca.render()
        
    elif page == "📁 Data Management":
        st.title("Data Management")
        
        tab1, tab2, tab3 = st.tabs(["Upload Data", "Export Data", "Failure Mode Library"])
        
        with tab1:
            excel_handler = ExcelHandler(db_manager)
            excel_handler.render_upload_interface()
            
        with tab2:
            excel_handler = ExcelHandler(db_manager)
            excel_handler.render_export_interface()
            
        with tab3:
            from modules.failure_modes import FailureModeManager
            fm_manager = FailureModeManager(db_manager)
            fm_manager.render()
    
    elif page == "🔗 SAP Integration":
        sap_integration = SAPIntegration(db_manager)
        sap_integration.render()
        
    elif page == "📈 Reports & Analytics":
        st.title("Reports & Analytics")
        dashboard = Dashboard(db_manager)
        dashboard.render_analytics()
    
    # Footer
    st.sidebar.markdown("---")
    st.sidebar.markdown("**APM-AI v1.0**")
    st.sidebar.markdown("Powered by AI & OREDA Data")

if __name__ == "__main__":
    main()

import streamlit as st
import os
from modules.ai_assistant import AIAssistant
from modules.dashboard import Dashboard
from modules.fmea_generator import FMEAGenerator
from modules.criticality_analysis import CriticalityAnalysis
from modules.pm_optimization import PMOptimization
from modules.bad_actor_analysis import BadActorAnalysis
from modules.rca_analysis import RCAAnalysis
from modules.excel_handler import ExcelHandler
from modules.sap_integration import SAPIntegration
from utils.database import DatabaseManager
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
    
    # Initialize AI Assistant
    ai_assistant = AIAssistant()
    
    # Sidebar navigation
    st.sidebar.title("APM-AI Platform")
    st.sidebar.markdown("---")
    
    # Main navigation menu
    page = st.sidebar.selectbox(
        "Navigation",
        [
            "🏠 Dashboard",
            "🤖 AI Assistant",
            "⚠️ FMEA Generator",
            "🔍 Equipment Criticality",
            "🔧 PM Optimization", 
            "📊 Bad Actor Analysis",
            "🔬 Root Cause Analysis",
            "📁 Data Management",
            "🔗 SAP Integration",
            "📈 Reports & Analytics"
        ]
    )
    
    # Main content area
    if page == "🏠 Dashboard":
        dashboard = Dashboard(db_manager)
        dashboard.render()
        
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
        fmea_gen = FMEAGenerator(db_manager, ai_assistant)
        fmea_gen.render()
        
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

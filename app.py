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
from modules.reliabot_cli import ReliabotCLI
from modules.landing_page import render_landing_page
from modules.auth import is_authenticated, get_current_user, AuthenticationManager
from modules.admin_panel import render_admin_panel
from utils.database import DatabaseManager
from utils.email_sender import get_email_sender
from database.init_db import initialize_database
from utils.security import initialize_session_security, check_session_timeout, update_session_activity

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
    
    # Custom CSS for ChatGPT/Replit-style interface
    st.markdown("""
    <style>
    /* Replit-style button styling */
    .stButton > button {
        border-radius: 8px;
        border: 1px solid rgba(0, 0, 0, 0.1);
        background-color: rgba(240, 242, 245, 0.6);
        color: #1a1a1a;
        font-weight: 500;
        padding: 0.5rem 1rem;
        transition: all 0.2s ease;
    }
    
    .stButton > button:hover {
        background-color: rgba(230, 232, 235, 0.8);
        border-color: rgba(0, 0, 0, 0.15);
        transform: translateY(-1px);
    }
    
    .stButton > button:active {
        transform: translateY(0);
    }
    
    /* Control buttons inside chat (compact) */
    div[data-testid="column"] .stButton > button {
        font-size: 0.85rem;
        padding: 0.35rem 0.6rem;
    }
    
    /* Chat input styling */
    .stChatInput > div > div > input {
        border-radius: 10px;
        border: 1px solid rgba(0, 0, 0, 0.1);
        background-color: rgba(255, 255, 255, 0.9);
        font-size: 0.95rem;
        padding: 0.6rem 1rem;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #f8f9fa;
    }
    
    /* File uploader clean styling */
    .stFileUploader {
        border-radius: 8px;
    }
    
    /* Neon green indicator glow animation */
    @keyframes neon-glow {
        0%, 100% { box-shadow: 0 0 8px #00ff00, 0 0 12px #00ff00; }
        50% { box-shadow: 0 0 15px #00ff00, 0 0 20px #00ff00; }
    }
    
    /* Cleaner margins */
    .stMarkdown p {
        margin-bottom: 0.5rem;
    }
    
    /* Chat container styling */
    .stChatMessage {
        padding: 0.5rem;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Initialize database
    db_manager = init_app()
    
    # Check authentication status
    if not is_authenticated():
        # Show landing page with login/registration
        render_landing_page()
        return
    
    # Initialize session security only for authenticated users
    initialize_session_security(st.session_state)
    
    # Check session timeout (30 minutes of inactivity)
    is_timed_out, remaining = check_session_timeout(st.session_state)
    if is_timed_out:
        # Clear ALL session keys for complete logout
        keys_to_clear = list(st.session_state.keys())
        for key in keys_to_clear:
            del st.session_state[key]
        st.warning("Your session has expired due to inactivity. Please log in again.")
        st.rerun()
    
    # Update activity timestamp on each interaction
    update_session_activity(st.session_state)
    
    # User is authenticated - show main application
    current_user = get_current_user()
    
    # Initialize AI Assistant
    ai_assistant = AIAssistant()
    
    # ========== SIDEBAR LAYOUT ==========
    
    with st.sidebar:
        # User details and menu at top
        if current_user:
            user_col1, user_col2 = st.columns([4, 1])
            with user_col1:
                st.markdown(f"**{current_user.get('full_name', 'User')}**")
                st.caption(f"{current_user.get('email', '')}")
            with user_col2:
                if st.button("⋮", key="user_menu", help="User menu"):
                    st.session_state.show_user_menu = not st.session_state.get('show_user_menu', False)
            
            if st.session_state.get('show_user_menu', False):
                st.markdown("---")
                if st.button("Profile Settings", use_container_width=True):
                    st.info("Profile settings coming soon")
                if st.button("Preferences", use_container_width=True):
                    st.info("Preferences coming soon")
                st.markdown("---")
        
        st.markdown("---")
    
    # Main navigation menu
    st.sidebar.subheader("Main Menu")
    
    # Build menu options based on admin status
    menu_options = [
        "Dashboard",
        "Reliabot CLI",
        "Project Reliability Support",
        "FMEA Generator",
        "RCM Generator",
        "Equipment Criticality",
        "PM Optimization", 
        "Bad Actor Analysis",
        "Root Cause Analysis",
        "Data Management",
        "SAP Integration",
        "Reports & Analytics"
    ]
    
    # Add Admin Panel option for admin users
    if current_user and current_user.get('is_admin', False):
        menu_options.insert(0, "Admin Panel")
    
    page = st.sidebar.selectbox(
        "Navigate to:",
        menu_options,
        label_visibility="collapsed",
        key="main_menu_selection"
    )
    
    # Track current page for Reliabot context awareness
    st.session_state.current_page = page
    
    # Debug: Show current page selection (remove after verification)
    # st.sidebar.caption(f"Selected: {page}")
    
    st.sidebar.markdown("---")
    
    # Logout button at bottom
    st.sidebar.markdown("---")
    if st.sidebar.button("Logout", use_container_width=True):
        email_sender = get_email_sender()
        auth_manager = AuthenticationManager(email_sender=email_sender)
        auth_manager.logout_user()
        st.rerun()
    
    # Handle Custom Assistant interface (shown when user clicks Custom button)
    if "show_custom_assistant" in st.session_state and st.session_state.show_custom_assistant:
        # Show API key input interface
        st.title("🤖 Add Your Own AI Assistant")
        st.markdown("### Configure your custom AI Assistant")
        
        with st.form("custom_assistant_form"):
            st.markdown("**Enter your AI credentials**")
            
            custom_api_key = st.text_input(
                "API Key",
                type="password",
                help="Your AI API key (starts with 'sk-')"
            )
            
            custom_assistant_id = st.text_input(
                "Assistant ID (Optional)",
                help="Your custom Assistant ID (starts with 'asst_'). Leave blank to use standard model."
            )
            
            col1, col2 = st.columns([1, 1])
            with col1:
                save_button = st.form_submit_button("💾 Save and Activate", use_container_width=True)
            with col2:
                cancel_button = st.form_submit_button("❌ Cancel", use_container_width=True)
            
            if cancel_button:
                st.session_state.show_custom_assistant = False
                st.rerun()
            
            if save_button:
                if custom_api_key and custom_api_key.startswith("sk-"):
                    st.session_state.custom_api_key = custom_api_key
                    st.session_state.custom_assistant_id = custom_assistant_id if custom_assistant_id else None
                    st.success("✅ Custom AI Assistant configured successfully!")
                    st.info("You can now chat with your custom assistant below.")
                else:
                    st.error("❌ Please enter a valid API key (starts with 'sk-')")
        
        # Show chat interface if custom API key is configured
        if "custom_api_key" in st.session_state and st.session_state.custom_api_key:
            st.markdown("---")
            st.markdown("### Chat with Your Assistant")
            
            # Initialize custom assistant messages
            if "custom_assistant_messages" not in st.session_state:
                st.session_state.custom_assistant_messages = []
            
            # Display chat messages
            for message in st.session_state.custom_assistant_messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
            
            # Chat input
            if prompt := st.chat_input("Ask your custom assistant..."):
                st.session_state.custom_assistant_messages.append({"role": "user", "content": prompt})
                with st.chat_message("user"):
                    st.markdown(prompt)
                
                with st.chat_message("assistant"):
                    with st.spinner("Processing..."):
                        try:
                            from openai import OpenAI
                            custom_client = OpenAI(api_key=st.session_state.custom_api_key)
                            
                            # Use custom assistant or standard chat
                            if st.session_state.get("custom_assistant_id"):
                                # Use Assistants API
                                st.info("Custom Assistant API integration coming soon. Using standard chat for now.")
                                response = custom_client.chat.completions.create(
                                    model="gpt-4",
                                    messages=st.session_state.custom_assistant_messages
                                )
                                assistant_response = response.choices[0].message.content
                            else:
                                # Use standard chat
                                response = custom_client.chat.completions.create(
                                    model="gpt-4",
                                    messages=st.session_state.custom_assistant_messages
                                )
                                assistant_response = response.choices[0].message.content
                            
                            st.markdown(assistant_response)
                            st.session_state.custom_assistant_messages.append({
                                "role": "assistant",
                                "content": assistant_response
                            })
                        except Exception as e:
                            error_msg = f"❌ Error: {str(e)}"
                            st.error(error_msg)
                            st.session_state.custom_assistant_messages.append({
                                "role": "assistant",
                                "content": error_msg
                            })
            
            # Clear conversation button
            if st.button("🗑️ Clear Conversation"):
                st.session_state.custom_assistant_messages = []
                st.rerun()
    
    # ========== MAIN CONTENT AREA ==========
    # Main content area for different pages
    if page == "Admin Panel":
        render_admin_panel()
    
    elif page == "Dashboard":
        dashboard = Dashboard(db_manager)
        dashboard.render()
    
    elif page == "Reliabot CLI":
        reliabot_cli = ReliabotCLI()
        reliabot_cli.render()
    
    elif page == "Project Reliability Support":
        project_support = ProjectReliabilitySupport(db_manager, ai_assistant)
        project_support.render()
    
    elif page == "FMEA Generator":
        fmea_gen = EnhancedFMEAGenerator(db_manager, ai_assistant)
        fmea_gen.render()
    
    elif page == "RCM Generator":
        rcm_gen = RCMGenerator(db_manager, ai_assistant)
        rcm_gen.render()
        
    elif page == "Equipment Criticality":
        criticality = CriticalityAnalysis(db_manager, ai_assistant)
        criticality.render()
        
    elif page == "PM Optimization":
        pm_opt = PMOptimization(db_manager, ai_assistant)
        pm_opt.render()
        
    elif page == "Bad Actor Analysis":
        bad_actor = BadActorAnalysis(db_manager, ai_assistant)
        bad_actor.render()
        
    elif page == "Root Cause Analysis":
        rca = RCAAnalysis(db_manager, ai_assistant)
        rca.render()
        
    elif page == "Data Management":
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
    
    elif page == "SAP Integration":
        sap_integration = SAPIntegration(db_manager)
        sap_integration.render()
        
    elif page == "Reports & Analytics":
        st.title("Reports & Analytics")
        dashboard = Dashboard(db_manager)
        dashboard.render_analytics()
    
    # Footer removed - sidebar branding relocated to user details section

if __name__ == "__main__":
    main()

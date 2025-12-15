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
    
    # Initialize auto mode state
    if "reliabot_auto_mode" not in st.session_state:
        st.session_state.reliabot_auto_mode = False
    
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
    
    # ========== RELIABOT CHAT IN SIDEBAR ==========
    
    # Initialize session state
    if "reliabot_messages" not in st.session_state:
        st.session_state.reliabot_messages = []
    if "reliabot_thread_id" not in st.session_state:
        st.session_state.reliabot_thread_id = None
    if "reliabot_uploads" not in st.session_state:
        st.session_state.reliabot_uploads = []
    if "autofill_payloads" not in st.session_state:
        st.session_state.autofill_payloads = {}
    if "pending_autofill" not in st.session_state:
        st.session_state.pending_autofill = None
    if "show_attachment_panel" not in st.session_state:
        st.session_state.show_attachment_panel = False
    
    with st.sidebar:
        # Reliabot Header with logo, status, and controls
        header_col1, header_col2, header_col3, header_col4 = st.columns([0.8, 3.5, 0.7, 1])
        
        with header_col1:
            # Robot logo - glows green when auto mode is active
            if st.session_state.reliabot_auto_mode:
                st.markdown('<div style="font-size: 24px; text-align: center; filter: drop-shadow(0 0 8px #00ff00);">🤖</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="font-size: 24px; text-align: center; opacity: 0.6;">🤖</div>', unsafe_allow_html=True)
        
        with header_col2:
            st.markdown("### Reliabot")
        
        with header_col3:
            # Auto/Manual toggle - shows current mode
            mode_text = "Auto" if st.session_state.reliabot_auto_mode else "Mnl"
            mode_color = "#00ff00" if st.session_state.reliabot_auto_mode else "#999999"
            
            # Display mode button with current state
            button_html = f"""
            <div style="text-align: center; margin-top: 8px;">
                <div style="font-size: 11px; color: {mode_color}; font-weight: bold;">{mode_text}</div>
            </div>
            """
            
            if st.button("⚙️", key="auto_manual_toggle", help="Toggle Auto/Manual mode", use_container_width=True):
                st.session_state.reliabot_auto_mode = not st.session_state.reliabot_auto_mode
                st.rerun()
            
            st.markdown(button_html, unsafe_allow_html=True)
        
        with header_col4:
            # Status indicator - green if connected, red if offline
            if ai_assistant.reliabot_enabled:
                st.markdown('<div style="width: 16px; height: 16px; background: #00ff00; border-radius: 50%; box-shadow: 0 0 8px #00ff00; margin-top: 8px;"></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="width: 16px; height: 16px; background: #ff0000; border-radius: 50%; margin-top: 8px;"></div>', unsafe_allow_html=True)
        
        # Small status text
        if st.session_state.reliabot_uploads:
            st.caption(f"📎 {len(st.session_state.reliabot_uploads)} file(s) attached")
        else:
            st.caption("Ask anything about your assets")
        
        # Chat messages container with controls inside
        chat_container = st.container(height=320)
        with chat_container:
            for message in st.session_state.reliabot_messages:
                with st.chat_message(message["role"]):
                    if message["role"] == "assistant":
                        ai_assistant._render_mathematical_response(message["content"])
                    else:
                        st.markdown(message["content"])
        
        # Controls inside chat interface (ChatGPT style)
        ctrl_cols = st.columns([1, 1, 1, 1])
        
        with ctrl_cols[0]:
            if st.button("Attach", key="attach_btn", help="Attach files", use_container_width=True):
                st.session_state.show_attachment_panel = not st.session_state.show_attachment_panel
                st.rerun()
        
        with ctrl_cols[1]:
            if st.button("Clear", key="clear_chat_icon", help="Clear chat", use_container_width=True):
                st.session_state.reliabot_messages = []
                st.session_state.reliabot_thread_id = None
                st.rerun()
        
        # Quick action buttons (only show if files are uploaded)
        if st.session_state.reliabot_uploads:
            with ctrl_cols[2]:
                if st.button("FMEA", use_container_width=True, key="quick_fmea", help="Extract FMEA"):
                    if st.session_state.reliabot_thread_id:
                        with st.spinner("Extracting..."):
                            result = ai_assistant.extract_fmea_data_simple(st.session_state.reliabot_thread_id)
                            if result.get("data"):
                                from datetime import datetime
                                st.session_state.autofill_payloads["fmea"] = {
                                    "data": result["data"],
                                    "timestamp": datetime.now().isoformat(),
                                    "source": "Quick action",
                                    "warnings": result.get("warnings", [])
                                }
                                st.session_state.reliabot_messages.append({
                                    "role": "assistant",
                                    "content": "✅ FMEA data ready! Check **FMEA Generator**."
                                })
                                st.rerun()
            
            with ctrl_cols[3]:
                if st.button("RCM", use_container_width=True, key="quick_rcm", help="Extract RCM"):
                    if st.session_state.reliabot_thread_id:
                        with st.spinner("Extracting..."):
                            result = ai_assistant.extract_rcm_data_simple(st.session_state.reliabot_thread_id)
                            if result.get("data"):
                                from datetime import datetime
                                st.session_state.autofill_payloads["rcm"] = {
                                    "data": result["data"],
                                    "timestamp": datetime.now().isoformat(),
                                    "source": "Quick action",
                                    "warnings": result.get("warnings", [])
                                }
                                st.session_state.reliabot_messages.append({
                                    "role": "assistant",
                                    "content": "✅ RCM data ready! Check **RCM Generator**."
                                })
                                st.rerun()
        
        # Attachment panel (toggleable like Replit)
        if st.session_state.show_attachment_panel:
            with st.container():
                st.markdown("##### Attach Files")
                
                uploaded_file = st.file_uploader(
                    "Choose file",
                    type=['pdf', 'docx', 'doc', 'xlsx', 'xls', 'csv', 'txt'],
                    help="PDF, Word, Excel, CSV, Text (Max 10MB)",
                    label_visibility="collapsed",
                    key="reliabot_file_upload"
                )
                
                if uploaded_file:
                    file_size_mb = uploaded_file.size / (1024 * 1024)
                    if file_size_mb > 10:
                        st.error(f"File too large ({file_size_mb:.1f}MB). Max 10MB.")
                    else:
                        st.info(f"{uploaded_file.name} ({file_size_mb:.2f}MB)")
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("Upload", use_container_width=True, key="upload_btn"):
                                result = ai_assistant.upload_file_to_reliabot(
                                    uploaded_file,
                                    st.session_state.reliabot_thread_id if st.session_state.reliabot_thread_id else ""
                                )
                                
                                if result["error"]:
                                    st.error(f"❌ {result['error']}")
                                else:
                                    upload_info = {
                                        "filename": uploaded_file.name,
                                        "size_mb": file_size_mb,
                                        "type": uploaded_file.type,
                                        "openai_file_id": result.get("file_id"),
                                        "timestamp": result.get("timestamp")
                                    }
                                    st.session_state.reliabot_uploads.append(upload_info)
                                    
                                    if result.get("thread_id"):
                                        st.session_state.reliabot_thread_id = result["thread_id"]
                                    
                                    st.session_state.pending_autofill = None
                                    st.session_state.pending_fill_proposal = False
                                    
                                    st.session_state.reliabot_messages.append({
                                        "role": "assistant",
                                        "content": f"Uploaded: **{uploaded_file.name}**"
                                    })
                                    st.session_state.show_attachment_panel = False
                                    st.rerun()
                        with col2:
                            if st.button("Cancel", use_container_width=True):
                                st.session_state.show_attachment_panel = False
                                st.rerun()
                
                # Show uploaded files
                if st.session_state.reliabot_uploads:
                    st.markdown("**Attached:**")
                    for idx, upload in enumerate(st.session_state.reliabot_uploads):
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.caption(f"{upload['filename']}")
                        with col2:
                            if st.button("×", key=f"remove_{idx}", help="Remove"):
                                st.session_state.reliabot_uploads.pop(idx)
                                st.rerun()
    
    # Auto mode proactive suggestions
    with st.sidebar:
        # CRITICAL: Only generate proactive suggestions when Auto mode is explicitly enabled
        current_module = st.session_state.get("current_page", "")
        auto_mode_enabled = st.session_state.get("reliabot_auto_mode", False)
        
        # Initialize auto mode tracking
        if "last_auto_suggestion_module" not in st.session_state:
            st.session_state.last_auto_suggestion_module = ""
        
        # Double-check: Auto mode must be ON and Reliabot must be available
        if auto_mode_enabled and ai_assistant.reliabot_enabled and current_module:
            # Provide suggestions when user navigates to a new module (only in Auto mode)
            if current_module != st.session_state.last_auto_suggestion_module:
                st.session_state.last_auto_suggestion_module = current_module
                
                # Generate proactive suggestion based on module
                suggestion_prompts = {
                    "FMEA Generator": "The user just opened the FMEA Generator. Provide a brief, helpful tip about starting a FMEA analysis (max 2 sentences).",
                    "RCM Generator": "The user just opened the RCM Generator. Provide a brief, helpful tip about RCM analysis (max 2 sentences).",
                    "Bad Actor Analysis": "The user just opened Bad Actor Analysis. Provide a brief tip about identifying problematic equipment (max 2 sentences).",
                    "Root Cause Analysis": "The user just opened Root Cause Analysis. Provide a brief tip about RCA methodology (max 2 sentences).",
                    "Equipment Criticality": "The user just opened Equipment Criticality. Provide a brief tip about criticality assessment (max 2 sentences).",
                }
                
                if current_module in suggestion_prompts:
                    # Generate auto suggestion in background (don't block UI)
                    try:
                        result = ai_assistant.chat_with_reliabot(
                            user_message=suggestion_prompts[current_module],
                            thread_id=st.session_state.reliabot_thread_id if st.session_state.reliabot_thread_id else "",
                            current_module=current_module,
                            auto_mode=True
                        )
                        
                        if not result.get("error") and result.get("response"):
                            # Add as assistant message with auto mode indicator
                            st.session_state.reliabot_messages.append({
                                "role": "assistant",
                                "content": f"💡 **Auto Suggestion**: {result['response']}"
                            })
                            
                            if result.get("thread_id"):
                                st.session_state.reliabot_thread_id = result["thread_id"]
                    except Exception as e:
                        # Silently fail for auto suggestions
                        print(f"Auto suggestion error: {e}")
    
    # Chat input (ChatGPT/Replit style)
    with st.sidebar:
        if prompt := st.chat_input("Message Reliabot...", key="reliabot_input"):
            # Add user message
            st.session_state.reliabot_messages.append({"role": "user", "content": prompt})
            
            # Check for confirmation first (to avoid treating "yes, fill it" as a new fill command)
            # Get current module and auto mode status
            current_module = st.session_state.get("current_page", "")
            auto_mode = st.session_state.get("reliabot_auto_mode", False)
            
            # Only treat as confirmation if Reliabot recently made a fill proposal
            import re
            prompt_lower = prompt.lower()
            # Remove punctuation for better matching
            prompt_normalized = re.sub(r'[^\w\s]', '', prompt_lower).strip()
            # Tokenize into words for exact matching
            prompt_words = set(prompt_normalized.split())
            
            # Check for pending proposal using explicit state tracking (more reliable than parsing messages)
            # Set proposal flag when Reliabot makes a fill offer
            has_pending_proposal = st.session_state.get("pending_fill_proposal", False)
            
            # If no explicit flag, fall back to checking last assistant message
            if not has_pending_proposal and len(st.session_state.reliabot_messages) >= 2:
                last_assistant_msg = None
                # Find the most recent assistant message
                for msg in reversed(st.session_state.reliabot_messages):
                    if msg["role"] == "assistant":
                        last_assistant_msg = msg["content"].lower()
                        break
                
                if last_assistant_msg:
                    proposal_indicators = [
                        "would you like me to fill",
                        "reply yes, fill it",
                        "reply yes to proceed",
                        "should i fill",
                        "want me to fill",
                        "shall i fill"
                    ]
                    has_pending_proposal = any(indicator in last_assistant_msg for indicator in proposal_indicators)
                    # Set the flag for next iteration
                    if has_pending_proposal:
                        st.session_state.pending_fill_proposal = True
            
            # TOKEN-BASED VALIDATION: More robust than exact-match whitelist
            # Check for required tokens and disqualifiers
            
            word_count = len(prompt_words)
            is_very_short = word_count <= 6  # Allow slightly longer for natural language
            
            # Words that DISQUALIFY confirmation (hesitation, deferral, review)
            # Include stemmed variants to catch "checking", "reviewed", "verifying", etc.
            disqualifying_words = {
                "but", "wait", "waiting", "hold", "holding",
                "review", "reviewing", "reviewed",
                "check", "checking", "checked",
                "verify", "verifying", "verified",
                "first", "before", "after", "once", "when", "if", "maybe", "might",
                "let", "lets", "need", "needing", "needed",
                "should", "could", "would", "later", "tomorrow",
                "not", "dont", "no", "stop", "stopping", "stopped", "pause", "pausing"
            }
            has_disqualifying = bool(disqualifying_words & prompt_words)
            
            # BALANCED APPROACH: Context-aware confirmation detection
            # When there's a pending proposal, the context provides clarity
            # Allow standalone affirmatives ("yes") or fill verbs ("fill it")
            
            affirmative_tokens = {"yes", "ok", "okay", "sure", "yep", "yeah"}
            fill_verb_tokens = {"fill", "do"}
            
            has_affirmative = bool(affirmative_tokens & prompt_words)
            has_fill_verb = bool(fill_verb_tokens & prompt_words)
            
            # Confirmation is TRUE if:
            # 1. There's a pending proposal (provides context)
            # 2. Response is short (≤6 words)
            # 3. Contains affirmative OR fill verb (context makes either sufficient)
            # 4. NO disqualifying words (safety check)
            is_confirmation = (
                has_pending_proposal and
                is_very_short and
                (has_affirmative or has_fill_verb) and
                not has_disqualifying
            )
            
            # Check if user is confirming a previous fill proposal            
            if is_confirmation and st.session_state.reliabot_thread_id and current_module:
                # User confirmed - use cached payload if available
                # Clear the proposal flag since user responded
                st.session_state.pending_fill_proposal = False
                
                # Check for cached pending_autofill payload
                pending = st.session_state.get("pending_autofill")
                
                if pending and pending.get("payload"):
                    # Use cached payload - NO re-extraction needed!
                    from datetime import datetime
                    form_type = pending.get("form_type")
                    payload_data = pending.get("payload")
                    
                    # Use payload AS-IS (don't rebuild to avoid dropping fields)
                    if form_type == "fmea":
                        st.session_state.autofill_payloads["fmea"] = {
                            "data": payload_data,  # Use complete payload structure
                            "timestamp": datetime.now().isoformat(),
                            "source": "Reliabot conversational fill",
                            "warnings": []
                        }
                        confirm_msg = "✅ Done! I've prepared the FMEA data. Navigate to FMEA Generator to see the auto-fill banner."
                        st.session_state.reliabot_messages.append({"role": "assistant", "content": confirm_msg})
                        
                    elif form_type == "rcm":
                        st.session_state.autofill_payloads["rcm"] = {
                            "data": payload_data,  # Use complete payload structure
                            "timestamp": datetime.now().isoformat(),
                            "source": "Reliabot conversational fill",
                            "warnings": []
                        }
                        confirm_msg = "✅ Done! I've prepared the RCM data. Navigate to RCM Generator to see the auto-fill banner."
                        st.session_state.reliabot_messages.append({"role": "assistant", "content": confirm_msg})
                    
                    # Clear pending payload after using it
                    st.session_state.pending_autofill = None
                    
                elif ai_assistant.reliabot_enabled:
                    # Fallback: No cached payload - use legacy extraction
                    if "FMEA" in current_page:
                        with st.spinner("🤖 Extracting FMEA data..."):
                            fill_result = ai_assistant.extract_fmea_data_simple(st.session_state.reliabot_thread_id)
                            if fill_result.get("data"):
                                from datetime import datetime
                                st.session_state.autofill_payloads["fmea"] = {
                                    "data": fill_result["data"],
                                    "timestamp": datetime.now().isoformat(),
                                    "source": "Reliabot legacy extraction",
                                    "warnings": fill_result.get("warnings", [])
                                }
                                confirm_msg = "✅ Done! I've prepared the FMEA data. Navigate to FMEA Generator."
                                st.session_state.reliabot_messages.append({"role": "assistant", "content": confirm_msg})
                    
                    elif "RCM" in current_page:
                        with st.spinner("🤖 Extracting RCM data..."):
                            fill_result = ai_assistant.extract_rcm_data_simple(st.session_state.reliabot_thread_id)
                            if fill_result.get("data"):
                                from datetime import datetime
                                st.session_state.autofill_payloads["rcm"] = {
                                    "data": fill_result["data"],
                                    "timestamp": datetime.now().isoformat(),
                                    "source": "Reliabot legacy extraction",
                                    "warnings": fill_result.get("warnings", [])
                                }
                                confirm_msg = "✅ Done! I've prepared the RCM data. Navigate to RCM Generator."
                                st.session_state.reliabot_messages.append({"role": "assistant", "content": confirm_msg})
                else:
                    response = "❌ Reliabot is offline. Please check the API connection."
                    st.session_state.reliabot_messages.append({"role": "assistant", "content": response})
            
            else:
                # Not a confirmation - get response from Reliabot first
                fill_keywords = ["fill this", "populate", "complete this", "auto-fill", "autofill", "fill out"]
                is_fill_command = any(keyword in prompt.lower() for keyword in fill_keywords)
                
                # Get response from Reliabot
                if ai_assistant.reliabot_enabled:
                    with st.spinner("Thinking..."):
                        # Add page context to the prompt for intelligent filling
                        enhanced_prompt = prompt
                        if is_fill_command and current_page:
                            enhanced_prompt = f"""
User is on: {current_page}
User request: {prompt}

CONTEXT: The user wants you to help fill a form. Based on the page they're on ({current_page}), analyze the uploaded documents (if any) and suggest what data should be filled.

If you can extract relevant data, respond in this format:
"I can help fill the {current_page} form! Based on the uploaded document, I found:
[List the key data points you extracted]

Would you like me to fill the form with this data? Reply 'Yes, fill it' to proceed."

If no relevant data is available, politely explain what information you need.
"""
                        
                        result = ai_assistant.chat_with_reliabot(
                            enhanced_prompt, 
                            st.session_state.reliabot_thread_id if st.session_state.reliabot_thread_id else "",
                            current_module=current_module,
                            auto_mode=auto_mode
                        )
                        
                        if result["error"]:
                            response = f"❌ Error: {result['error']}"
                            st.session_state.reliabot_messages.append({"role": "assistant", "content": response})
                            # Clear flags on error
                            st.session_state.pending_fill_proposal = False
                            st.session_state.pending_autofill = None
                        else:
                            response = result["response"]
                            st.session_state.reliabot_thread_id = result["thread_id"]
                            st.session_state.reliabot_messages.append({"role": "assistant", "content": response})
                            
                            # Check for autofill_payload from Reliabot
                            if result.get("autofill_payload"):
                                from datetime import datetime
                                payload = result["autofill_payload"]
                                form_type = payload.get("form_type")
                                
                                # Store pending autofill data
                                st.session_state.pending_autofill = {
                                    "form_type": form_type,
                                    "payload": payload,
                                    "timestamp": datetime.now().isoformat()
                                }
                                
                                # Set proposal flag to enable confirmation flow
                                st.session_state.pending_fill_proposal = True
                                
                                print(f"✅ Stored pending autofill payload for {form_type}")
                            else:
                                # No payload from Reliabot - clear flags if not a fill request
                                # (Keep flags if it's a fill request, in case they try again)
                                if not is_fill_command:
                                    st.session_state.pending_fill_proposal = False
                                    st.session_state.pending_autofill = None
                else:
                    response = "❌ Reliabot is offline. Please check the API connection."
                    st.session_state.reliabot_messages.append({"role": "assistant", "content": response})
                    # Clear flags if offline
                    st.session_state.pending_fill_proposal = False
                    st.session_state.pending_autofill = None
            
            st.rerun()
    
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
    # Display Reliabot mode status in main content area (always visible, highest z-index)
    mode_enabled = st.session_state.get("reliabot_auto_mode", False)
    if mode_enabled:
        st.markdown("""
        <div style="position: fixed !important; top: 60px !important; right: 20px !important; z-index: 999999 !important; 
                    background: rgba(0, 255, 0, 0.15) !important; border: 2px solid #00ff00 !important; 
                    border-radius: 20px !important; padding: 8px 16px !important; font-size: 13px !important; 
                    color: #00ff00 !important; font-weight: bold !important; box-shadow: 0 2px 8px rgba(0, 255, 0, 0.3) !important;">
            ⚡ Auto Mode Active
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="position: fixed !important; top: 60px !important; right: 20px !important; z-index: 999999 !important; 
                    background: rgba(153, 153, 153, 0.15) !important; border: 2px solid #999999 !important; 
                    border-radius: 20px !important; padding: 8px 16px !important; font-size: 13px !important; 
                    color: #999999 !important; font-weight: bold !important; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2) !important;">
            ⚙️ Manual Mode
        </div>
        """, unsafe_allow_html=True)
    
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

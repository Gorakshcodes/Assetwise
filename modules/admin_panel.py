import streamlit as st
import pandas as pd
from modules.auth import AuthenticationManager, get_current_user
from utils.email_sender import get_email_sender
from datetime import datetime

def render_admin_panel():
    """Render admin panel for user management"""
    
    # Check if user is admin
    current_user = get_current_user()
    if not current_user or not current_user.get('is_admin', False):
        st.error("⛔ Access Denied - Admin privileges required")
        st.info("Please contact your system administrator for access.")
        st.stop()
    
    st.title("🔐 Admin Panel - User Management")
    st.markdown("---")
    
    # Initialize auth manager
    email_sender = get_email_sender()
    auth_manager = AuthenticationManager(email_sender=email_sender)
    
    # Get all users
    users = auth_manager.get_all_users()
    
    # Create tabs for different admin functions
    tab1, tab2, tab3 = st.tabs(["👥 All Users", "🔑 Password Reset", "⚙️ User Management"])
    
    # TAB 1: All Users with Bulk Selection
    with tab1:
        st.subheader("Registered Users")
        
        if users:
            # Display summary stats
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Users", len(users))
            with col2:
                active_users = sum(1 for u in users if u['is_active'])
                st.metric("Active Users", active_users)
            with col3:
                admin_users = sum(1 for u in users if u['is_admin'])
                st.metric("Admin Users", admin_users)
            with col4:
                recent_logins = sum(1 for u in users if u['last_login_at'])
                st.metric("Ever Logged In", recent_logins)
            
            st.markdown("---")
            
            # Initialize session state for selected users
            if 'selected_users' not in st.session_state:
                st.session_state.selected_users = []
            
            # Bulk action buttons
            st.markdown("#### Bulk Actions")
            bulk_col1, bulk_col2, bulk_col3, bulk_col4 = st.columns([2, 2, 2, 2])
            
            with bulk_col1:
                select_all = st.checkbox("Select All", key="select_all_users")
                # Update individual checkbox states when Select All is toggled
                if select_all:
                    for idx in range(len(users)):
                        st.session_state[f"user_check_{idx}"] = True
                else:
                    # Check if we need to unselect all
                    if 'prev_select_all' in st.session_state and st.session_state.prev_select_all:
                        for idx in range(len(users)):
                            st.session_state[f"user_check_{idx}"] = False
                st.session_state.prev_select_all = select_all
            
            with bulk_col2:
                if st.button("❌ Deactivate Selected", use_container_width=True, type="secondary"):
                    if st.session_state.selected_users:
                        success, message, count = auth_manager.admin_bulk_deactivate(st.session_state.selected_users)
                        if success:
                            st.success(f"✅ {message}")
                            st.session_state.selected_users = []
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
                    else:
                        st.warning("No users selected")
            
            with bulk_col3:
                if st.button("🗑️ Delete Selected", use_container_width=True, type="secondary"):
                    if st.session_state.selected_users:
                        if 'confirm_bulk_delete' not in st.session_state:
                            st.session_state.confirm_bulk_delete = True
                            st.warning(f"⚠️ Click again to confirm deletion of {len(st.session_state.selected_users)} user(s)")
                        else:
                            success, message, count = auth_manager.admin_bulk_delete(st.session_state.selected_users)
                            if success:
                                st.success(f"✅ {message}")
                                st.session_state.selected_users = []
                                del st.session_state.confirm_bulk_delete
                                st.rerun()
                            else:
                                st.error(f"❌ {message}")
                    else:
                        st.warning("No users selected")
            
            with bulk_col4:
                if st.button("📥 Export CSV", use_container_width=True):
                    df = pd.DataFrame(users)
                    for date_col in ['created_at', 'last_login_at', 'password_updated_at']:
                        if date_col in df.columns:
                            df[date_col] = pd.to_datetime(df[date_col]).dt.strftime('%Y-%m-%d %H:%M')
                    csv = df.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv,
                        file_name=f"users_export_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
            
            st.markdown("---")
            
            # Update selected_users list based on checkbox states
            current_selections = []
            for idx, user in enumerate(users):
                checkbox_key = f"user_check_{idx}"
                if checkbox_key in st.session_state and st.session_state[checkbox_key]:
                    current_selections.append(user['email'])
            st.session_state.selected_users = current_selections
            
            # Display selected count
            st.markdown(f"**Selected: {len(st.session_state.selected_users)} user(s)**")
            
            for idx, user in enumerate(users):
                col_check, col_name, col_email, col_status, col_admin, col_actions = st.columns([0.5, 2, 2.5, 1.5, 1.5, 2])
                
                with col_check:
                    is_checked = user['email'] in st.session_state.selected_users
                    st.checkbox("", value=is_checked, key=f"user_check_{idx}", label_visibility="collapsed")
                
                with col_name:
                    st.text(user['full_name'])
                
                with col_email:
                    st.text(user['email'])
                
                with col_status:
                    if user['is_active']:
                        st.success("✅ Active")
                    else:
                        st.error("❌ Inactive")
                
                with col_admin:
                    if user['is_admin']:
                        st.info("👑 Admin")
                    else:
                        st.text("User")
                
                with col_actions:
                    if st.button("🗑️", key=f"delete_{idx}", help="Delete user"):
                        success, message = auth_manager.admin_delete_user(user['email'])
                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)
                
                st.markdown("---")
        else:
            st.info("No users registered yet.")
    
    # TAB 2: Password Reset with Manual Entry
    with tab2:
        st.subheader("Reset User Password")
        st.markdown("Set a new password for any user manually or generate a random one.")
        
        if users:
            user_emails = [u['email'] for u in users]
            
            with st.form("password_reset_form"):
                selected_email = st.selectbox(
                    "Select User",
                    options=user_emails,
                    help="Choose the user whose password you want to reset"
                )
                
                password_mode = st.radio(
                    "Password Mode",
                    options=["Enter Custom Password", "Auto-Generate Random Password"],
                    horizontal=True
                )
                
                new_password = None
                if password_mode == "Enter Custom Password":
                    new_password = st.text_input(
                        "New Password",
                        type="password",
                        placeholder="Enter new password (min 4 characters)",
                        help="Admin will manually set this password"
                    )
                    confirm_password = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter password"
                    )
                else:
                    st.info("A random 12-character password will be generated and sent to user's email")
                
                submit = st.form_submit_button("🔄 Reset Password", use_container_width=True, type="primary")
                
                if submit:
                    if password_mode == "Enter Custom Password":
                        # Manual password entry mode
                        if not new_password:
                            st.error("❌ Please enter a new password")
                        elif new_password != confirm_password:
                            st.error("❌ Passwords do not match")
                        elif len(new_password) < 4:
                            st.error("❌ Password must be at least 4 characters long")
                        else:
                            success, message = auth_manager.admin_set_password(selected_email, new_password)
                            if success:
                                st.success(f"✅ {message}")
                                st.info(f"**New Password Set:** `{new_password}`")
                                st.caption("(Please share this password securely with the user)")
                            else:
                                st.error(f"❌ {message}")
                    else:
                        # Auto-generate mode
                        success, message, generated_password = auth_manager.admin_reset_password(selected_email)
                        if success:
                            st.success(f"✅ {message}")
                            if generated_password:
                                st.info(f"**Generated Password:** `{generated_password}`")
                                st.caption("(Password has been sent to user's email)")
                        else:
                            st.error(f"❌ {message}")
        else:
            st.info("No users available for password reset.")
    
    # TAB 3: User Management
    with tab3:
        st.subheader("Manage User Access")
        
        if users:
            user_emails = [u['email'] for u in users]
            
            col1, col2 = st.columns(2)
            
            # Activate/Deactivate Users
            with col1:
                st.markdown("#### Activate/Deactivate Users")
                
                with st.form("toggle_status_form"):
                    user_to_toggle = st.selectbox(
                        "Select User",
                        options=user_emails,
                        key="toggle_user"
                    )
                    
                    action = st.radio(
                        "Action",
                        options=["Activate", "Deactivate"],
                        horizontal=True
                    )
                    
                    submit_toggle = st.form_submit_button("Apply", use_container_width=True)
                    
                    if submit_toggle:
                        activate = action == "Activate"
                        success, message = auth_manager.admin_toggle_user_status(user_to_toggle, activate)
                        
                        if success:
                            st.success(f"✅ {message}")
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
            
            # Grant/Revoke Admin Privileges
            with col2:
                st.markdown("#### Manage Admin Privileges")
                
                with st.form("admin_privileges_form"):
                    user_for_admin = st.selectbox(
                        "Select User",
                        options=user_emails,
                        key="admin_user"
                    )
                    
                    admin_action = st.radio(
                        "Action",
                        options=["Grant Admin", "Revoke Admin"],
                        horizontal=True
                    )
                    
                    submit_admin = st.form_submit_button("Apply", use_container_width=True)
                    
                    if submit_admin:
                        make_admin = admin_action == "Grant Admin"
                        success, message = auth_manager.admin_make_admin(user_for_admin, make_admin)
                        
                        if success:
                            st.success(f"✅ {message}")
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
            
            st.markdown("---")
            
            # Quick actions section
            st.markdown("#### Quick Actions")
            
            action_col1, action_col2 = st.columns(2)
            
            with action_col1:
                if st.button("🔄 Refresh User List", use_container_width=True):
                    st.rerun()
            
            with action_col2:
                if st.button("📊 View Activity Log", use_container_width=True, disabled=True):
                    st.info("Activity logging feature coming soon!")
        else:
            st.info("No users available for management.")

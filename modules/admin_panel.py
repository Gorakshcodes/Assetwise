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
    
    # Create tabs for different admin functions
    tab1, tab2, tab3 = st.tabs(["👥 All Users", "🔑 Password Reset", "⚙️ User Management"])
    
    # TAB 1: All Users
    with tab1:
        st.subheader("Registered Users")
        
        # Get all users
        users = auth_manager.get_all_users()
        
        if users:
            # Convert to DataFrame for better display
            df = pd.DataFrame(users)
            
            # Format dates
            for date_col in ['created_at', 'last_login_at', 'password_updated_at']:
                if date_col in df.columns:
                    df[date_col] = pd.to_datetime(df[date_col]).dt.strftime('%Y-%m-%d %H:%M')
            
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
            
            # Display users table
            st.dataframe(
                df[[
                    'full_name', 'email', 'company', 'phone',
                    'is_active', 'is_admin', 'created_at', 'last_login_at'
                ]],
                use_container_width=True,
                hide_index=True
            )
            
            # Export option
            if st.button("📥 Export Users to CSV"):
                csv = df.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"users_export_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
        else:
            st.info("No users registered yet.")
    
    # TAB 2: Password Reset
    with tab2:
        st.subheader("Reset User Password")
        st.markdown("Generate a new password for any user and send it to their email.")
        
        # Get list of users
        user_emails = [u['email'] for u in users]
        
        with st.form("password_reset_form"):
            selected_email = st.selectbox(
                "Select User",
                options=user_emails,
                help="Choose the user whose password you want to reset"
            )
            
            st.warning("⚠️ This will generate a new random password and send it to the user's email.")
            
            submit = st.form_submit_button("🔄 Reset Password", use_container_width=True)
            
            if submit:
                success, message, new_password = auth_manager.admin_reset_password(selected_email)
                
                if success:
                    st.success(f"✅ {message}")
                    
                    # Show password in test mode
                    if new_password:
                        st.info(f"**New Password:** `{new_password}`")
                        st.caption("(Password has been sent to user's email)")
                else:
                    st.error(f"❌ {message}")
    
    # TAB 3: User Management
    with tab3:
        st.subheader("Manage User Access")
        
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
        
        # Bulk actions section
        st.markdown("#### Quick Actions")
        
        action_col1, action_col2 = st.columns(2)
        
        with action_col1:
            if st.button("🔄 Refresh User List", use_container_width=True):
                st.rerun()
        
        with action_col2:
            if st.button("📊 View Activity Log", use_container_width=True, disabled=True):
                st.info("Activity logging feature coming soon!")

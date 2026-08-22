import streamlit as st
from modules.auth import AuthenticationManager, is_authenticated
from utils.email_sender import get_email_sender
import time


def validate_email(email: str) -> bool:
    """Basic email validation"""
    return '@' in email and '.' in email.split('@')[1]


def validate_phone(phone: str) -> bool:
    """Basic phone validation"""
    return len(phone.strip()) >= 10


def render_landing_page():
    """Render professional landing page with login and registration"""
    
    # Professional header
    st.markdown("""
    <style>
        .main-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 60px 20px;
            text-align: center;
            color: white;
            border-radius: 10px;
            margin-bottom: 40px;
        }
        .main-header h1 {
            font-size: 42px;
            font-weight: 700;
            margin-bottom: 15px;
            letter-spacing: -0.5px;
        }
        .main-header p {
            font-size: 18px;
            opacity: 0.95;
            max-width: 600px;
            margin: 0 auto;
        }
        .logo-container {
            text-align: center;
            margin-bottom: 20px;
        }
        .logo {
            width: 80px;
            height: 80px;
            background: white;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 36px;
            font-weight: bold;
            color: #667eea;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        .brand-mark {
            width: 80px;
            height: 80px;
            display: inline-block;
        }
        .feature-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 40px 0;
        }
        .feature-card {
            background: #f8f9fa;
            padding: 25px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }
        .feature-card h4 {
            color: #2c3e50;
            margin-bottom: 10px;
            font-size: 16px;
            font-weight: 600;
        }
        .feature-card p {
            color: #555;
            font-size: 14px;
            line-height: 1.6;
        }
        .credentials-box {
            background: #e8f5e9;
            border-left: 4px solid #4caf50;
            padding: 20px;
            margin: 20px 0;
            border-radius: 4px;
        }
        .credentials-box h4 {
            color: #2e7d32;
            margin-bottom: 15px;
        }
        .credentials-box p {
            font-size: 14px;
            margin: 8px 0;
        }
        .credentials-box strong {
            color: #1b5e20;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Brand mark and header
    st.markdown("""
    <div class="logo-container">
        <img class="brand-mark" alt="APM" src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxNjAgMTYwIiByb2xlPSJpbWciIGFyaWEtbGFiZWxsZWRieT0idGl0bGUgZGVzYyI+CiAgPHRpdGxlIGlkPSJ0aXRsZSI+QVBNIG1hcms8L3RpdGxlPgogIDxkZXNjIGlkPSJkZXNjIj5BIGdlb21ldHJpYyBibHVlIGFuZCB2aW9sZXQgbWFyayBmb3IgdGhlIEFQTSBwbGF0Zm9ybTwvZGVzYz4KICA8ZGVmcz4KICAgIDxsaW5lYXJHcmFkaWVudCBpZD0iYXBtLWdyYWRpZW50IiB4MT0iMTgiIHkxPSIxOCIgeDI9IjE0MiIgeTI9IjE0MiIgZ3JhZGllbnRVbml0cz0idXNlclNwYWNlT25Vc2UiPgogICAgICA8c3RvcCBzdG9wLWNvbG9yPSIjMjU2M0VCIi8+CiAgICAgIDxzdG9wIG9mZnNldD0iMSIgc3RvcC1jb2xvcj0iIzZEMjhEOSIvPgogICAgPC9saW5lYXJHcmFkaWVudD4KICA8L2RlZnM+CiAgPHJlY3QgeD0iOCIgeT0iOCIgd2lkdGg9IjE0NCIgaGVpZ2h0PSIxNDQiIHJ4PSIzNiIgZmlsbD0idXJsKCNhcG0tZ3JhZGllbnQpIi8+CiAgPHBhdGggZD0iTTQyIDExNiA2Ny41IDQ0aDI1TDExOCAxMTZIOTlsLTUuNC0xN0g2Ni4zbC01LjUgMTdINDJabTI5LjYtMzFoMTYuOEw4MCA1OC43IDcxLjYgODVaIiBmaWxsPSIjZmZmIi8+CiAgPHBhdGggZD0iTTEwNSA0NGgxM3Y3MmgtMTN6IiBmaWxsPSIjRENFN0ZGIiBvcGFjaXR5PSIuOSIvPgo8L3N2Zz4=">
    </div>
    <div class="main-header">
        <h1>APM-AI Platform</h1>
        <p>Asset Performance Management with Artificial Intelligence</p>
        <p style="font-size: 14px; margin-top: 10px;">Optimize equipment reliability, maintenance strategies, and operational performance</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Features section
    st.markdown("""
    <div class="feature-grid">
        <div class="feature-card">
            <h4>AI-Powered Analysis</h4>
            <p>Leverage Reliabot for intelligent equipment analysis, FMEA generation, and root cause analysis</p>
        </div>
        <div class="feature-card">
            <h4>Reliability Management</h4>
            <p>Comprehensive tools for criticality analysis, PM optimization, and bad actor identification</p>
        </div>
        <div class="feature-card">
            <h4>Project Support</h4>
            <p>End-to-end reliability support from P&ID analysis to SAP integration</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Check if forgot password is active
    if 'show_forgot_password' in st.session_state and st.session_state.show_forgot_password:
        render_forgot_password_form()
    else:
        # Login and Registration tabs
        tab1, tab2 = st.tabs(["Login", "Register"])
        
        with tab1:
            render_login_form()
        
        with tab2:
            render_registration_form()


def render_login_form():
    """Render login form"""
    st.subheader("Login to Your Account")
    st.markdown("Access the APM-AI platform with your credentials")
    
    with st.form("login_form"):
        email = st.text_input(
            "Email Address",
            placeholder="your.email@company.com"
        )
        
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            submit = st.form_submit_button("Login", use_container_width=True, type="primary")
        
        with col2:
            forgot = st.form_submit_button("Forgot Password?", use_container_width=True)
        
        if submit:
            if not email or not password:
                st.error("Please enter both email and password")
            else:
                email_sender = get_email_sender()
                auth_manager = AuthenticationManager(email_sender=email_sender)
                
                success, message, user_data = auth_manager.login_user(email, password)
                
                if success:
                    st.session_state.auth_user = user_data
                    st.success(message)
                    st.info(f"Welcome back, {user_data['full_name']}")
                    st.rerun()
                else:
                    st.error(message)
        
        if forgot:
            st.session_state.show_forgot_password = True
            st.rerun()


def render_forgot_password_form():
    """Render forgot password form"""
    st.subheader("Reset Your Password")
    
    # Initialize session state for token display
    if 'displayed_reset_token' not in st.session_state:
        st.session_state.displayed_reset_token = None
    
    # Check if we should show the reset form (after getting token)
    if 'show_reset_form' in st.session_state and st.session_state.show_reset_form:
        
        # Show the token if available
        if st.session_state.displayed_reset_token:
            st.success("Password reset token generated successfully.")
            st.info(f"**Your Reset Token:** `{st.session_state.displayed_reset_token}`")
            st.caption("Copy the token above and paste it below")
            st.markdown("---")
        
        st.markdown("Enter your reset token and new password")
        
        with st.form("password_reset_form"):
            token = st.text_input(
                "Reset Token",
                placeholder="Paste the token you received"
            )
            
            new_password = st.text_input(
                "New Password",
                type="password",
                placeholder="Enter your new password (min 4 characters)"
            )
            
            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Re-enter your new password"
            )
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                submit = st.form_submit_button("Reset Password", use_container_width=True, type="primary")
            
            with col2:
                back = st.form_submit_button("Back", use_container_width=True)
            
            if submit:
                if not token:
                    st.error("Please enter the reset token")
                elif not new_password:
                    st.error("Please enter a new password")
                elif len(new_password) < 4:
                    st.error("Password must be at least 4 characters long")
                elif new_password != confirm_password:
                    st.error("Passwords do not match")
                else:
                    email_sender = get_email_sender()
                    auth_manager = AuthenticationManager(email_sender=email_sender)
                    
                    success, message = auth_manager.reset_password_with_token(token, new_password)
                    
                    if success:
                        st.success(message)
                        st.info("You can now login with your new password!")
                        
                        # Clear state and go back to login
                        if 'show_reset_form' in st.session_state:
                            del st.session_state.show_reset_form
                        if 'show_forgot_password' in st.session_state:
                            del st.session_state.show_forgot_password
                        
                        st.balloons()
                        time.sleep(2)
                        st.rerun()
                    else:
                        st.error(message)
            
            if back:
                if 'show_reset_form' in st.session_state:
                    del st.session_state.show_reset_form
                st.rerun()
    else:
        # Show request token form
        st.markdown("Enter your email address to receive a password reset link")
        
        with st.form("forgot_password_form"):
            email = st.text_input(
                "Email Address",
                placeholder="your.email@company.com"
            )
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                submit = st.form_submit_button("Send Reset Link", use_container_width=True, type="primary")
            
            with col2:
                back = st.form_submit_button("Back to Login", use_container_width=True)
            
            if submit:
                if not email:
                    st.error("Please enter your email address")
                elif not validate_email(email):
                    st.error("Please enter a valid email address")
                else:
                    email_sender = get_email_sender()
                    auth_manager = AuthenticationManager(email_sender=email_sender)
                    
                    success, message, token = auth_manager.request_password_reset(email)
                    
                    if success:
                        # In test mode, store and show the token
                        if token:
                            st.session_state.displayed_reset_token = token
                            st.session_state.show_reset_form = True
                            st.rerun()
                        else:
                            st.success(message)
                    else:
                        st.error(message)
            
            if back:
                if 'show_forgot_password' in st.session_state:
                    del st.session_state.show_forgot_password
                st.rerun()


def render_registration_form():
    """Render registration form"""
    st.subheader("Create New Account")
    st.markdown("Register to access the APM-AI platform")
    
    with st.form("registration_form"):
        st.markdown("**Personal Information**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            full_name = st.text_input(
                "Full Name *",
                placeholder="John Doe"
            )
        
        with col2:
            phone = st.text_input(
                "Phone Number *",
                placeholder="+1-234-567-8900"
            )
        
        st.markdown("**Email Information**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            email = st.text_input(
                "Email Address *",
                placeholder="your.email@company.com"
            )
        
        with col2:
            company_email = st.text_input(
                "Company Email (Optional)",
                placeholder="name@yourcompany.com"
            )
        
        st.markdown("**Company Information**")
        
        company = st.text_input(
            "Company Name *",
            placeholder="Your Company Ltd."
        )
        
        terms_accepted = st.checkbox(
            "I accept the Terms of Service and Privacy Policy *"
        )
        
        submit = st.form_submit_button("Create Account", use_container_width=True, type="primary")
        
        if submit:
            errors = []
            
            if not full_name or len(full_name.strip()) < 2:
                errors.append("Please enter your full name")
            
            if not phone or not validate_phone(phone):
                errors.append("Please enter a valid phone number")
            
            if not email or not validate_email(email):
                errors.append("Please enter a valid email address")
            
            if not company or len(company.strip()) < 2:
                errors.append("Please enter your company name")
            
            if company_email and not validate_email(company_email):
                errors.append("Please enter a valid company email or leave it blank")
            
            if not terms_accepted:
                errors.append("Please accept the Terms of Service and Privacy Policy")
            
            if errors:
                for error in errors:
                    st.error(error)
            else:
                email_sender = get_email_sender()
                auth_manager = AuthenticationManager(email_sender=email_sender)
                
                with st.spinner("Creating your account..."):
                    success, message, generated_password = auth_manager.register_user(
                        full_name=full_name.strip(),
                        email=email.strip(),
                        phone=phone.strip(),
                        company=company.strip(),
                        company_email=company_email.strip() if company_email else None
                    )
                
                if success:
                    st.success(message)
                    
                    # Show credentials if in test mode (password returned)
                    if generated_password:
                        st.markdown(f"""
                        <div class="credentials-box">
                            <h4>Your Login Credentials (Test Mode)</h4>
                            <p><strong>Email:</strong> {email}</p>
                            <p><strong>Password:</strong> {generated_password}</p>
                            <p style="margin-top: 15px; font-size: 13px; color: #555;">
                                <strong>Note:</strong> In production, these credentials would be sent to your email.
                                Please save these credentials and use them to login.
                            </p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        st.info("You can now use these credentials to login from the Login tab.")
                    else:
                        st.info("Your login credentials have been sent to your email. Please check your inbox.")
                else:
                    st.error(message)

import streamlit as st
import re
from modules.auth import AuthenticationManager
from utils.email_sender import get_email_sender

def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_phone(phone: str) -> bool:
    """Validate phone number (basic validation)"""
    return len(phone) >= 10 and any(char.isdigit() for char in phone)

def render_landing_page():
    """Render the landing page with login and registration"""
    
    # Custom CSS for better styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        padding: 2rem 0;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .feature-box {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🏭 APM-AI Platform</h1>
        <h3>Asset Performance Management with AI</h3>
        <p>Optimize equipment reliability, maintenance strategies, and operational performance</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Check if user is coming from email verification
    query_params = st.query_params
    mode = query_params.get('mode') if query_params else None
    token = query_params.get('token') if query_params else None
    
    if mode == 'verify' and token:
        render_email_verification(token)
        return
    
    # Login/Registration tabs
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        render_login_form()
    
    with tab2:
        render_registration_form()
    
    # Features section
    st.markdown("---")
    st.markdown("### 🎯 Platform Features")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="feature-box">
            <h4>🤖 AI-Powered Analysis</h4>
            <p>Leverage Reliabot for intelligent equipment analysis, FMEA generation, and root cause analysis</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-box">
            <h4>📊 Reliability Management</h4>
            <p>Comprehensive tools for criticality analysis, PM optimization, and bad actor identification</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="feature-box">
            <h4>🏗️ Project Support</h4>
            <p>End-to-end reliability support from P&ID analysis to SAP integration</p>
        </div>
        """, unsafe_allow_html=True)

def render_login_form():
    """Render login form"""
    st.subheader("Welcome Back!")
    
    with st.form("login_form"):
        email = st.text_input(
            "Email Address*",
            placeholder="your.email@company.com",
            help="Enter your registered email address"
        )
        
        password = st.text_input(
            "Password*",
            type="password",
            placeholder="Enter your password",
            help="Enter your account password"
        )
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            submit = st.form_submit_button("🔐 Login", use_container_width=True)
        
        with col2:
            forgot_password = st.form_submit_button("🔑 Forgot Password?", use_container_width=True)
        
        if submit:
            if not email or not password:
                st.error("Please enter both email and password")
            else:
                # Initialize auth manager
                email_sender = get_email_sender()
                auth_manager = AuthenticationManager(email_sender=email_sender)
                
                # Attempt login
                success, message, user_data = auth_manager.login_user(email, password)
                
                if success:
                    st.session_state.auth_user = user_data
                    st.success(f"✅ {message}")
                    st.info(f"Welcome back, {user_data['full_name']}!")
                    st.rerun()
                else:
                    st.error(f"❌ {message}")
        
        if forgot_password:
            st.info("Password reset functionality will be available soon. Please contact support if you've forgotten your password.")

def render_registration_form():
    """Render registration form"""
    st.subheader("Create New Account")
    st.info("📧 After registration, you'll receive an email verification link to activate your account.")
    
    with st.form("registration_form"):
        # Personal Information
        st.markdown("**Personal Information**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            full_name = st.text_input(
                "Full Name*",
                placeholder="John Doe",
                help="Enter your full name"
            )
        
        with col2:
            phone = st.text_input(
                "Phone Number*",
                placeholder="+1-234-567-8900",
                help="Enter your phone number with country code"
            )
        
        # Email Information
        st.markdown("**Email Information**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            email = st.text_input(
                "Email Address*",
                placeholder="your.email@company.com",
                help="This will be your login email. Verification link will be sent here."
            )
        
        with col2:
            company_email = st.text_input(
                "Company Email (Optional)",
                placeholder="name@yourcompany.com",
                help="Your official company email address (if different)"
            )
        
        # Company Information
        st.markdown("**Company Information**")
        
        company = st.text_input(
            "Company Name*",
            placeholder="Your Company Ltd.",
            help="Enter your company or organization name"
        )
        
        # Terms and Conditions
        terms_accepted = st.checkbox(
            "I accept the Terms of Service and Privacy Policy*",
            help="You must accept the terms to create an account"
        )
        
        submit = st.form_submit_button("📝 Register", use_container_width=True)
        
        if submit:
            # Validation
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
                    st.error(f"❌ {error}")
            else:
                # Initialize auth manager
                email_sender = get_email_sender()
                auth_manager = AuthenticationManager(email_sender=email_sender)
                
                # Register user
                with st.spinner("Creating your account..."):
                    success, message, token = auth_manager.register_user(
                        full_name=full_name.strip(),
                        email=email.strip(),
                        phone=phone.strip(),
                        company=company.strip(),
                        company_email=company_email.strip() if company_email else None
                    )
                
                if success:
                    st.success(f"✅ {message}")
                    st.balloons()
                    
                    # Check if in test mode
                    test_mode = email_sender and (email_sender.test_mode or email_sender.provider == 'none')
                    
                    if test_mode and token:
                        # TEST MODE: Show verification link directly
                        st.markdown("### 🧪 Test Mode Active")
                        st.info("""
                        **Email service is in TEST MODE** (no external email provider configured).
                        
                        For testing purposes, click the verification link below instead of checking your email:
                        """)
                        
                        # Generate verification link
                        repl_url = st.get_option("browser.serverAddress") or "http://localhost:5000"
                        verification_link = f"{repl_url}?mode=verify&token={token}"
                        
                        # Display clickable link
                        st.markdown(f"**👇 Click here to verify your email:**")
                        st.markdown(f"[✅ Verify Email and Set Password]({verification_link})")
                        st.code(verification_link, language=None)
                        
                        st.success("""
                        **Testing Flow:**
                        1. ✅ Registration complete
                        2. 👆 Click the verification link above
                        3. 🔑 Set your password
                        4. 🚀 Login to access the platform
                        """)
                        
                    else:
                        # PRODUCTION MODE: Normal email instructions
                        st.info("""
                        **Next Steps:**
                        1. Check your email inbox for verification link
                        2. Click the verification link
                        3. Set up your password
                        4. Login to access the platform
                        
                        **Note:** The verification link expires in 24 hours.
                        """)
                else:
                    st.error(f"❌ {message}")

def render_email_verification(token: str):
    """Render email verification page"""
    st.markdown("""
    <div class="main-header">
        <h1>📧 Email Verification</h1>
        <p>Verifying your email address...</p>
    </div>
    """, unsafe_allow_html=True)
    
    email_sender = get_email_sender()
    auth_manager = AuthenticationManager(email_sender=email_sender)
    
    # Check if we already verified this token (stored in session)
    session_key = f"verified_user_{token}"
    if session_key in st.session_state:
        # Token already verified, get user_id from session
        success = True
        message = "Email verified successfully! Please set your password."
        user_id = st.session_state[session_key]
    else:
        # Verify token for the first time
        success, message, user_id = auth_manager.verify_email_token(token)
        
        # Store user_id in session if successful
        if success and user_id:
            st.session_state[session_key] = user_id
    
    if success:
        st.success(f"✅ {message}")
        
        # Password setup form
        st.markdown("### 🔐 Set Up Your Password")
        
        with st.form("password_setup_form"):
            password = st.text_input(
                "Password*",
                type="password",
                placeholder="Enter a strong password (min 8 characters)",
                help="Password must be at least 8 characters long"
            )
            
            confirm_password = st.text_input(
                "Confirm Password*",
                type="password",
                placeholder="Re-enter your password"
            )
            
            submit = st.form_submit_button("🔒 Set Password & Complete Registration")
            
            if submit:
                if not password or not confirm_password:
                    st.error("Please enter and confirm your password")
                elif password != confirm_password:
                    st.error("Passwords do not match")
                elif len(password) < 8:
                    st.error("Password must be at least 8 characters long")
                else:
                    # Set password
                    if user_id is not None:
                        pwd_success, pwd_message = auth_manager.set_user_password(user_id, password)
                    else:
                        pwd_success, pwd_message = False, "Invalid user ID"
                    
                    if pwd_success:
                        st.success(f"✅ {pwd_message}")
                        st.balloons()
                        
                        # Clear session verification data
                        session_key = f"verified_user_{token}"
                        if session_key in st.session_state:
                            del st.session_state[session_key]
                        
                        st.info("🎉 Your account is now ready! Please login to access the platform.")
                        
                        # Auto-redirect to login after 2 seconds
                        st.query_params.clear()
                        st.rerun()
                    else:
                        st.error(f"❌ {pwd_message}")
    else:
        st.error(f"❌ {message}")
        
        if st.button("Back to Login Page"):
            st.query_params.clear()
            st.rerun()

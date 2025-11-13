import streamlit as st
import bcrypt
import secrets
import string
from datetime import datetime
from typing import Dict, Optional, Tuple
from database.models import User, get_session
from sqlalchemy.exc import IntegrityError
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AuthenticationManager:
    """Manage user authentication and registration"""
    
    def __init__(self, email_sender=None):
        self.email_sender = email_sender
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception as e:
            logger.error(f"Password verification error: {str(e)}")
            return False
    
    def generate_password(self, length: int = 12) -> str:
        """Generate a secure random password"""
        # Include uppercase, lowercase, digits, and special characters
        characters = string.ascii_letters + string.digits + "!@#$%^&*()"
        password = ''.join(secrets.choice(characters) for _ in range(length))
        return password
    
    def register_user(self, full_name: str, email: str, phone: str, 
                     company: str, company_email: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
        """
        Register a new user with auto-generated password and send credentials via email
        Returns: (success, message, generated_password)
        """
        session = get_session()
        
        try:
            # Validate email format
            if not email or '@' not in email:
                return False, "Invalid email address", None
            
            # Check if user already exists
            existing_user = session.query(User).filter_by(email=email.lower().strip()).first()
            if existing_user:
                return False, "An account with this email already exists. Please login.", None
            
            # Generate secure password
            generated_password = self.generate_password(12)
            password_hash = self.hash_password(generated_password)
            
            # Create new user with auto-generated password
            new_user = User(
                full_name=full_name,
                email=email.lower().strip(),
                phone=phone,
                company=company,
                company_email=company_email.lower().strip() if company_email else None,
                password_hash=password_hash,
                is_verified=True,  # Auto-verified
                is_active=True
            )
            
            session.add(new_user)
            session.commit()
            
            # Check if we can send email (production mode) or display credentials (test mode)
            test_mode = not self.email_sender or (
                hasattr(self.email_sender, 'test_mode') and self.email_sender.test_mode
            ) or (
                hasattr(self.email_sender, 'provider') and self.email_sender.provider == 'none'
            )
            
            if test_mode:
                # Test mode: return password to display on screen
                logger.info(f"User registered successfully (test mode): {email}")
                return True, "Registration successful!", generated_password
            else:
                # Production mode: send credentials via email
                email_sent = self._send_credentials_email(email, full_name, generated_password)
                if email_sent:
                    logger.info(f"User registered successfully: {email}")
                    return True, "Registration successful! Your login credentials have been sent to your email.", None
                else:
                    logger.warning(f"Failed to send credentials email to {email}")
                    # Email failed, show credentials on screen as fallback
                    return True, "Registration successful! Email delivery failed, your credentials are shown below.", generated_password
            
        except IntegrityError as e:
            session.rollback()
            logger.error(f"Database integrity error: {str(e)}")
            return False, "Email already registered. Please try logging in.", None
        except Exception as e:
            session.rollback()
            logger.error(f"Registration error: {str(e)}")
            return False, f"Registration failed: {str(e)}", None
        finally:
            session.close()
    
    
    def login_user(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict]]:
        """
        Authenticate user login
        Returns: (success, message, user_data)
        """
        session = get_session()
        
        try:
            user = session.query(User).filter_by(email=email.lower().strip()).first()
            
            if not user:
                return False, "Invalid email or password", None
            
            if not user.is_active:
                return False, "Your account has been deactivated. Please contact support.", None
            
            if not user.password_hash:
                return False, "Account not properly configured. Please contact support.", None
            
            # Verify password
            if not self.verify_password(password, user.password_hash):
                return False, "Invalid email or password", None
            
            # Update last login
            user.last_login_at = datetime.utcnow()
            session.commit()
            
            # Prepare user data for session
            user_data = {
                'id': user.id,
                'full_name': user.full_name,
                'email': user.email,
                'phone': user.phone,
                'company': user.company,
                'company_email': user.company_email,
                'last_login': user.last_login_at.isoformat() if user.last_login_at else None
            }
            
            logger.info(f"User logged in successfully: {user.email}")
            return True, "Login successful!", user_data
            
        except Exception as e:
            session.rollback()
            logger.error(f"Login error: {str(e)}")
            return False, f"Login failed: {str(e)}", None
        finally:
            session.close()
    
    def _send_credentials_email(self, email: str, full_name: str, password: str) -> bool:
        """Send login credentials via email"""
        try:
            if not self.email_sender:
                logger.warning("Email sender not configured")
                logger.info(f"LOGIN CREDENTIALS for {email}: {password}")
                return False
            
            subject = "Your APM-AI Login Credentials"
            
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #2c3e50;">Welcome to APM-AI Platform</h2>
                    
                    <p>Hello {full_name},</p>
                    
                    <p>Your account has been created successfully. Below are your login credentials:</p>
                    
                    <div style="background-color: #f8f9fa; padding: 20px; border-left: 4px solid #3498db; margin: 20px 0;">
                        <p style="margin: 5px 0;"><strong>Login Email:</strong> {email}</p>
                        <p style="margin: 5px 0;"><strong>Password:</strong> {password}</p>
                    </div>
                    
                    <p><strong>Important Security Notes:</strong></p>
                    <ul>
                        <li>Please keep your credentials secure</li>
                        <li>Do not share your password with anyone</li>
                        <li>Change your password after first login from your profile settings</li>
                    </ul>
                    
                    <p>You can now login to the platform using these credentials.</p>
                    
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                    
                    <p style="color: #7f8c8d; font-size: 12px;">
                        This is an automated message from APM-AI Platform. Please do not reply to this email.
                    </p>
                </div>
            </body>
            </html>
            """
            
            text_body = f"""
            Welcome to APM-AI Platform
            
            Hello {full_name},
            
            Your account has been created successfully. Below are your login credentials:
            
            Login Email: {email}
            Password: {password}
            
            Important Security Notes:
            - Please keep your credentials secure
            - Do not share your password with anyone
            - Change your password after first login from your profile settings
            
            You can now login to the platform using these credentials.
            """
            
            # Send email using configured sender
            return self.email_sender.send_email(
                to_email=email,
                subject=subject,
                html_body=html_body,
                text_body=text_body
            )
            
        except Exception as e:
            logger.error(f"Send credentials email error: {str(e)}")
            return False
    
    def logout_user(self):
        """Clear session and logout user"""
        if 'auth_user' in st.session_state:
            logger.info(f"User logged out: {st.session_state.auth_user.get('email')}")
            del st.session_state.auth_user
        
        # Clear other session variables
        for key in list(st.session_state.keys()):
            if key.startswith('auth_'):
                del st.session_state[key]

def is_authenticated() -> bool:
    """Check if user is authenticated"""
    return 'auth_user' in st.session_state and st.session_state.auth_user is not None

def get_current_user() -> Optional[Dict]:
    """Get current authenticated user"""
    return st.session_state.get('auth_user')

def require_authentication():
    """Decorator to require authentication for a page"""
    if not is_authenticated():
        st.warning("⚠️ Please login to access this feature")
        st.stop()

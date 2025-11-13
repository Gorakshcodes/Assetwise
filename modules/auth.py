import streamlit as st
import bcrypt
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from database.models import User, EmailVerificationToken, get_session
from sqlalchemy.exc import IntegrityError
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AuthenticationManager:
    """Manage user authentication, registration, and email verification"""
    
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
    
    def generate_verification_token(self) -> str:
        """Generate secure random verification token"""
        return secrets.token_urlsafe(32)
    
    def hash_token(self, token: str) -> str:
        """Hash token for secure storage"""
        return hashlib.sha256(token.encode('utf-8')).hexdigest()
    
    def register_user(self, full_name: str, email: str, phone: str, 
                     company: str, company_email: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
        """
        Register a new user and send verification email
        Returns: (success, message, verification_token)
        """
        session = get_session()
        
        try:
            # Validate email format
            if not email or '@' not in email:
                return False, "Invalid email address", None
            
            # Check if user already exists
            existing_user = session.query(User).filter_by(email=email).first()
            if existing_user:
                if existing_user.is_verified:
                    return False, "An account with this email already exists. Please login.", None
                else:
                    # User exists but not verified - resend verification
                    return self._resend_verification(existing_user, session)
            
            # Create new user (unverified, no password yet)
            new_user = User(
                full_name=full_name,
                email=email.lower().strip(),
                phone=phone,
                company=company,
                company_email=company_email.lower().strip() if company_email else None,
                is_verified=False,
                is_active=True
            )
            
            session.add(new_user)
            session.flush()
            
            # Generate verification token
            token = self.generate_verification_token()
            token_hash = self.hash_token(token)
            
            verification_token = EmailVerificationToken(
                user_id=new_user.id,
                token_hash=token_hash,
                expires_at=datetime.utcnow() + timedelta(hours=24)
            )
            
            session.add(verification_token)
            session.commit()
            
            # Send verification email
            if self.email_sender:
                email_sent = self._send_verification_email(email, full_name, token)
                if not email_sent:
                    logger.warning(f"Failed to send verification email to {email}")
            
            logger.info(f"User registered successfully: {email}")
            return True, "Registration successful! Please check your email for verification link.", token
            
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
    
    def _resend_verification(self, user: User, session) -> Tuple[bool, str, Optional[str]]:
        """Resend verification email to unverified user"""
        try:
            # Generate new token
            token = self.generate_verification_token()
            token_hash = self.hash_token(token)
            
            verification_token = EmailVerificationToken(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=datetime.utcnow() + timedelta(hours=24)
            )
            
            session.add(verification_token)
            session.commit()
            
            # Send verification email
            if self.email_sender:
                self._send_verification_email(user.email, user.full_name, token)
            
            return True, "Verification email resent. Please check your inbox.", token
        except Exception as e:
            session.rollback()
            logger.error(f"Resend verification error: {str(e)}")
            return False, "Failed to resend verification email", None
    
    def verify_email_token(self, token: str) -> Tuple[bool, str, Optional[int]]:
        """
        Verify email token and return user_id if valid
        Returns: (success, message, user_id)
        """
        session = get_session()
        
        try:
            token_hash = self.hash_token(token)
            
            # Find token
            verification = session.query(EmailVerificationToken).filter_by(
                token_hash=token_hash
            ).first()
            
            if not verification:
                return False, "Invalid verification token", None
            
            # Check if already consumed
            if verification.consumed_at:
                return False, "This verification link has already been used", None
            
            # Check expiration
            if verification.expires_at < datetime.utcnow():
                return False, "Verification link has expired. Please request a new one.", None
            
            # Mark token as consumed
            verification.consumed_at = datetime.utcnow()
            
            # Mark user as verified
            user = session.query(User).filter_by(id=verification.user_id).first()
            if user:
                user.is_verified = True
                session.commit()
                logger.info(f"Email verified successfully for user: {user.email}")
                return True, "Email verified successfully! Please set your password.", user.id
            else:
                return False, "User not found", None
                
        except Exception as e:
            session.rollback()
            logger.error(f"Email verification error: {str(e)}")
            return False, f"Verification failed: {str(e)}", None
        finally:
            session.close()
    
    def set_user_password(self, user_id: int, password: str) -> Tuple[bool, str]:
        """Set password for verified user"""
        session = get_session()
        
        try:
            # Validate password strength
            if len(password) < 8:
                return False, "Password must be at least 8 characters long"
            
            user = session.query(User).filter_by(id=user_id).first()
            
            if not user:
                return False, "User not found"
            
            if not user.is_verified:
                return False, "Email not verified"
            
            # Hash and set password
            user.password_hash = self.hash_password(password)
            session.commit()
            
            logger.info(f"Password set successfully for user: {user.email}")
            return True, "Password set successfully! You can now login."
            
        except Exception as e:
            session.rollback()
            logger.error(f"Set password error: {str(e)}")
            return False, f"Failed to set password: {str(e)}"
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
            
            if not user.is_verified:
                return False, "Please verify your email before logging in", None
            
            if not user.is_active:
                return False, "Your account has been deactivated. Please contact support.", None
            
            if not user.password_hash:
                return False, "Please set your password first", None
            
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
    
    def _send_verification_email(self, email: str, full_name: str, token: str) -> bool:
        """Send verification email (placeholder for email integration)"""
        try:
            if not self.email_sender:
                logger.warning("Email sender not configured")
                # For development: print token to console
                logger.info(f"VERIFICATION TOKEN for {email}: {token}")
                return False
            
            # Get app URL (Replit domain or localhost)
            import os
            replit_domain = os.getenv('REPLIT_DEV_DOMAIN') or os.getenv('REPL_SLUG')
            if replit_domain:
                verification_url = f"https://{replit_domain}.repl.co?mode=verify&token={token}"
            else:
                verification_url = f"http://localhost:5000?mode=verify&token={token}"
            
            subject = "Verify Your APM-AI Account"
            
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #2c3e50;">Welcome to APM-AI Platform!</h2>
                    
                    <p>Hi {full_name},</p>
                    
                    <p>Thank you for registering with APM-AI. Please verify your email address by clicking the button below:</p>
                    
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{verification_url}" 
                           style="background-color: #3498db; color: white; padding: 12px 30px; 
                                  text-decoration: none; border-radius: 5px; display: inline-block;">
                            Verify Email Address
                        </a>
                    </div>
                    
                    <p>Or copy and paste this link into your browser:</p>
                    <p style="background-color: #f4f4f4; padding: 10px; word-break: break-all;">
                        {verification_url}
                    </p>
                    
                    <p><strong>This link will expire in 24 hours.</strong></p>
                    
                    <p>If you didn't create an account, please ignore this email.</p>
                    
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                    
                    <p style="color: #7f8c8d; font-size: 12px;">
                        This is an automated message from APM-AI Platform. Please do not reply to this email.
                    </p>
                </div>
            </body>
            </html>
            """
            
            text_body = f"""
            Welcome to APM-AI Platform!
            
            Hi {full_name},
            
            Thank you for registering with APM-AI. Please verify your email address by visiting:
            
            {verification_url}
            
            This link will expire in 24 hours.
            
            If you didn't create an account, please ignore this email.
            """
            
            # Send email using configured sender
            return self.email_sender.send_email(
                to_email=email,
                subject=subject,
                html_body=html_body,
                text_body=text_body
            )
            
        except Exception as e:
            logger.error(f"Send email error: {str(e)}")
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

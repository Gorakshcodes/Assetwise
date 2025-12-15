import streamlit as st
import bcrypt
import secrets
import string
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from database.models import User, get_session
from sqlalchemy.exc import IntegrityError
import logging
import time
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Rate limiting storage (in production, use Redis)
_login_attempts = defaultdict(list)  # email -> list of attempt timestamps
_lockout_until = {}  # email -> lockout expiry timestamp

# Security constants
MAX_LOGIN_ATTEMPTS = 5  # Max failed attempts before lockout
LOCKOUT_DURATION = 300  # 5 minutes lockout in seconds
ATTEMPT_WINDOW = 900  # 15 minute window for counting attempts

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
    
    
    def _check_rate_limit(self, email: str) -> Tuple[bool, str]:
        """
        Check if login attempt is rate limited
        Returns: (is_allowed, message)
        """
        email_key = email.lower().strip()
        current_time = time.time()
        
        # Check if account is locked out
        if email_key in _lockout_until:
            if current_time < _lockout_until[email_key]:
                remaining = int(_lockout_until[email_key] - current_time)
                return False, f"Too many failed attempts. Account locked for {remaining} seconds."
            else:
                # Lockout expired, clear it
                del _lockout_until[email_key]
                _login_attempts[email_key] = []
        
        # Clean old attempts outside the window
        _login_attempts[email_key] = [
            t for t in _login_attempts[email_key] 
            if current_time - t < ATTEMPT_WINDOW
        ]
        
        return True, ""
    
    def _record_failed_attempt(self, email: str) -> str:
        """Record a failed login attempt and return warning message if applicable"""
        email_key = email.lower().strip()
        current_time = time.time()
        
        _login_attempts[email_key].append(current_time)
        
        attempts_count = len(_login_attempts[email_key])
        remaining_attempts = MAX_LOGIN_ATTEMPTS - attempts_count
        
        if attempts_count >= MAX_LOGIN_ATTEMPTS:
            # Lock the account
            _lockout_until[email_key] = current_time + LOCKOUT_DURATION
            logger.warning(f"Account locked due to too many failed attempts: {email_key}")
            return f"Too many failed attempts. Account locked for {LOCKOUT_DURATION // 60} minutes."
        elif remaining_attempts <= 2:
            return f"Invalid credentials. {remaining_attempts} attempts remaining before lockout."
        
        return "Invalid email or password"
    
    def _clear_failed_attempts(self, email: str):
        """Clear failed attempts on successful login"""
        email_key = email.lower().strip()
        if email_key in _login_attempts:
            _login_attempts[email_key] = []
        if email_key in _lockout_until:
            del _lockout_until[email_key]
    
    def login_user(self, email: str, password: str) -> Tuple[bool, str, Optional[Dict]]:
        """
        Authenticate user login with rate limiting protection
        Returns: (success, message, user_data)
        """
        # Check rate limiting first
        is_allowed, lockout_msg = self._check_rate_limit(email)
        if not is_allowed:
            logger.warning(f"Rate limited login attempt for: {email}")
            return False, lockout_msg, None
        
        session = get_session()
        
        try:
            user = session.query(User).filter_by(email=email.lower().strip()).first()
            
            if not user:
                # Record failed attempt but use generic message
                fail_msg = self._record_failed_attempt(email)
                return False, fail_msg, None
            
            if not user.is_active:
                return False, "Your account has been deactivated. Please contact support.", None
            
            if not user.password_hash:
                return False, "Account not properly configured. Please contact support.", None
            
            # Verify password
            if not self.verify_password(password, user.password_hash):
                # Record failed attempt
                fail_msg = self._record_failed_attempt(email)
                return False, fail_msg, None
            
            # Successful login - clear failed attempts
            self._clear_failed_attempts(email)
            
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
                'is_admin': user.is_admin,  # Include admin status
                'last_login': user.last_login_at.isoformat() if user.last_login_at else None
            }
            
            logger.info(f"User logged in successfully: {user.email}")
            return True, "Login successful!", user_data
            
        except Exception as e:
            session.rollback()
            logger.error(f"Login error occurred")  # Don't log sensitive details
            return False, "Login failed. Please try again.", None
        finally:
            session.close()
    
    def _send_credentials_email(self, email: str, full_name: str, password: str) -> bool:
        """Send login credentials via email"""
        try:
            if not self.email_sender:
                logger.warning("Email sender not configured - credentials will be shown in UI")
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
    
    # ========== PASSWORD RESET METHODS ==========
    
    def request_password_reset(self, email: str) -> Tuple[bool, str, Optional[str]]:
        """Request password reset - generate token and send email"""
        from database.models import PasswordResetToken
        import hashlib
        from datetime import timedelta
        
        session = get_session()
        try:
            user = session.query(User).filter_by(email=email.lower().strip()).first()
            
            # Security: Don't reveal if email exists
            success_message = "If this email is registered, you will receive a password reset link shortly."
            
            if not user:
                logger.warning(f"Password reset requested for non-existent email: {email}")
                return True, success_message, None
            
            if not user.is_active:
                logger.warning(f"Password reset requested for inactive account: {email}")
                return True, success_message, None
            
            # Generate secure reset token
            reset_token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(reset_token.encode()).hexdigest()
            
            # Invalidate all previous tokens for this user
            session.query(PasswordResetToken).filter_by(
                user_id=user.id,
                consumed_at=None
            ).update({'consumed_at': datetime.utcnow()})
            
            # Create new reset token (expires in 1 hour)
            new_token = PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=datetime.utcnow() + timedelta(hours=1)
            )
            session.add(new_token)
            session.commit()
            
            logger.info(f"Password reset token generated for: {email}")
            
            # Send reset email
            self._send_password_reset_email(email, user.full_name, reset_token)
            
            return True, success_message, reset_token  # Return token for test mode
            
        except Exception as e:
            session.rollback()
            logger.error(f"Password reset request error: {str(e)}")
            return False, "Unable to process password reset request. Please try again.", None
        finally:
            session.close()
    
    def validate_reset_token(self, token: str) -> Tuple[bool, Optional[int]]:
        """Validate reset token and return user_id if valid"""
        from database.models import PasswordResetToken
        import hashlib
        
        session = get_session()
        try:
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            
            reset_token = session.query(PasswordResetToken).filter_by(
                token_hash=token_hash,
                consumed_at=None
            ).first()
            
            if not reset_token:
                return False, None
            
            # Check if expired
            if reset_token.expires_at < datetime.utcnow():
                return False, None
            
            return True, reset_token.user_id
            
        except Exception as e:
            logger.error(f"Token validation error: {str(e)}")
            return False, None
        finally:
            session.close()
    
    def reset_password_with_token(self, token: str, new_password: str) -> Tuple[bool, str]:
        """Reset password using valid token"""
        from database.models import PasswordResetToken
        import hashlib
        
        session = get_session()
        try:
            # Validate token
            is_valid, user_id = self.validate_reset_token(token)
            if not is_valid:
                return False, "Invalid or expired reset link. Please request a new one."
            
            # Get user
            user = session.query(User).filter_by(id=user_id).first()
            if not user:
                return False, "User not found."
            
            # Update password
            user.password_hash = self.hash_password(new_password)
            user.password_updated_at = datetime.utcnow()
            
            # Mark token as consumed
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            session.query(PasswordResetToken).filter_by(
                token_hash=token_hash
            ).update({'consumed_at': datetime.utcnow()})
            
            session.commit()
            
            logger.info(f"Password reset successful for user: {user.email}")
            return True, "Password reset successful! You can now login with your new password."
            
        except Exception as e:
            session.rollback()
            logger.error(f"Password reset error: {str(e)}")
            return False, f"Failed to reset password: {str(e)}"
        finally:
            session.close()
    
    def _send_password_reset_email(self, email: str, full_name: str, reset_token: str) -> bool:
        """Send password reset email"""
        try:
            if not self.email_sender or (hasattr(self.email_sender, 'provider') and self.email_sender.provider == 'none'):
                logger.warning("Email sender not configured - password reset token returned to caller")
                return False
            
            # In production, this would be the actual deployed URL
            reset_link = f"https://your-app.replit.app/?reset_token={reset_token}"
            
            subject = "Reset Your APM-AI Password"
            
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <h2 style="color: #2c3e50;">Password Reset Request</h2>
                    
                    <p>Hello {full_name},</p>
                    
                    <p>We received a request to reset your password for your APM-AI account.</p>
                    
                    <p>Click the button below to reset your password:</p>
                    
                    <div style="margin: 30px 0; text-align: center;">
                        <a href="{reset_link}" style="background-color: #3498db; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">Reset Password</a>
                    </div>
                    
                    <p>Or copy and paste this link into your browser:</p>
                    <p style="background-color: #f8f9fa; padding: 10px; word-break: break-all;">{reset_link}</p>
                    
                    <p><strong>Important:</strong></p>
                    <ul>
                        <li>This link will expire in 1 hour</li>
                        <li>If you didn't request this reset, please ignore this email</li>
                        <li>Your password will not change until you create a new one</li>
                    </ul>
                    
                    <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                    
                    <p style="color: #7f8c8d; font-size: 12px;">
                        This is an automated message from APM-AI Platform. Please do not reply to this email.
                    </p>
                </div>
            </body>
            </html>
            """
            
            text_body = f"""
            Password Reset Request
            
            Hello {full_name},
            
            We received a request to reset your password for your APM-AI account.
            
            Click this link to reset your password: {reset_link}
            
            This link will expire in 1 hour.
            
            If you didn't request this reset, please ignore this email.
            """
            
            return self.email_sender.send_email(
                to_email=email,
                subject=subject,
                html_body=html_body,
                text_body=text_body
            )
            
        except Exception as e:
            logger.error(f"Send password reset email error: {str(e)}")
            return False
    
    # ========== ADMIN METHODS ==========
    
    def get_all_users(self) -> list:
        """Get all registered users (admin only)"""
        session = get_session()
        try:
            users = session.query(User).order_by(User.created_at.desc()).all()
            return [{
                'id': user.id,
                'full_name': user.full_name,
                'email': user.email,
                'phone': user.phone,
                'company': user.company,
                'is_active': user.is_active,
                'is_admin': user.is_admin,
                'is_verified': user.is_verified,
                'created_at': user.created_at,
                'last_login_at': user.last_login_at,
                'password_updated_at': user.password_updated_at
            } for user in users]
        except Exception as e:
            logger.error(f"Get all users error: {str(e)}")
            return []
        finally:
            session.close()
    
    def admin_reset_password(self, user_email: str) -> Tuple[bool, str, Optional[str]]:
        """Admin: Reset user password and generate new credentials"""
        session = get_session()
        try:
            user = session.query(User).filter_by(email=user_email.lower().strip()).first()
            if not user:
                return False, "User not found", None
            
            # Generate new password
            new_password = self.generate_password(12)
            user.password_hash = self.hash_password(new_password)
            user.password_updated_at = datetime.utcnow()
            
            session.commit()
            
            # Send new credentials via email
            self._send_credentials_email(user.email, user.full_name, new_password)
            
            logger.info(f"Admin reset password for user: {user.email}")
            return True, "Password reset successfully", new_password
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin reset password error: {str(e)}")
            return False, f"Failed to reset password: {str(e)}", None
        finally:
            session.close()
    
    def admin_toggle_user_status(self, user_email: str, activate: bool) -> Tuple[bool, str]:
        """Admin: Activate or deactivate user account"""
        session = get_session()
        try:
            user = session.query(User).filter_by(email=user_email.lower().strip()).first()
            if not user:
                return False, "User not found"
            
            user.is_active = activate
            session.commit()
            
            status = "activated" if activate else "deactivated"
            logger.info(f"Admin {status} user: {user.email}")
            return True, f"User {status} successfully"
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin toggle user status error: {str(e)}")
            return False, f"Failed to update user status: {str(e)}"
        finally:
            session.close()
    
    def admin_make_admin(self, user_email: str, make_admin: bool) -> Tuple[bool, str]:
        """Admin: Grant or revoke admin privileges"""
        session = get_session()
        try:
            user = session.query(User).filter_by(email=user_email.lower().strip()).first()
            if not user:
                return False, "User not found"
            
            user.is_admin = make_admin
            session.commit()
            
            status = "granted" if make_admin else "revoked"
            logger.info(f"Admin privileges {status} for user: {user.email}")
            return True, f"Admin privileges {status} successfully"
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin make admin error: {str(e)}")
            return False, f"Failed to update admin status: {str(e)}"
        finally:
            session.close()
    
    def admin_set_password(self, user_email: str, new_password: str) -> Tuple[bool, str]:
        """Admin: Set custom password for user"""
        session = get_session()
        try:
            user = session.query(User).filter_by(email=user_email.lower().strip()).first()
            if not user:
                return False, "User not found"
            
            # Validate password
            if len(new_password) < 4:
                return False, "Password must be at least 4 characters long"
            
            # Set new password
            user.password_hash = self.hash_password(new_password)
            user.password_updated_at = datetime.utcnow()
            
            session.commit()
            
            logger.info(f"Admin set custom password for user: {user.email}")
            return True, "Password updated successfully"
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin set password error: {str(e)}")
            return False, f"Failed to set password: {str(e)}"
        finally:
            session.close()
    
    def admin_delete_user(self, user_email: str) -> Tuple[bool, str]:
        """Admin: Delete user permanently"""
        session = get_session()
        try:
            user = session.query(User).filter_by(email=user_email.lower().strip()).first()
            if not user:
                return False, "User not found"
            
            # Prevent self-deletion
            if hasattr(st.session_state, 'auth_user') and st.session_state.auth_user:
                if st.session_state.auth_user.get('email') == user.email:
                    return False, "Cannot delete your own account"
            
            user_email_copy = user.email
            session.delete(user)
            session.commit()
            
            logger.info(f"Admin deleted user: {user_email_copy}")
            return True, f"User {user_email_copy} deleted successfully"
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin delete user error: {str(e)}")
            return False, f"Failed to delete user: {str(e)}"
        finally:
            session.close()
    
    def admin_bulk_deactivate(self, user_emails: list) -> Tuple[bool, str, int]:
        """Admin: Deactivate multiple users at once"""
        session = get_session()
        try:
            count = 0
            for email in user_emails:
                user = session.query(User).filter_by(email=email.lower().strip()).first()
                if user:
                    user.is_active = False
                    count += 1
            
            session.commit()
            
            logger.info(f"Admin bulk deactivated {count} users")
            return True, f"Successfully deactivated {count} user(s)", count
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin bulk deactivate error: {str(e)}")
            return False, f"Failed to deactivate users: {str(e)}", 0
        finally:
            session.close()
    
    def admin_bulk_delete(self, user_emails: list) -> Tuple[bool, str, int]:
        """Admin: Delete multiple users at once"""
        session = get_session()
        try:
            # Prevent self-deletion
            current_email = None
            if hasattr(st.session_state, 'auth_user') and st.session_state.auth_user:
                current_email = st.session_state.auth_user.get('email')
            
            count = 0
            for email in user_emails:
                if email == current_email:
                    continue  # Skip current user
                
                user = session.query(User).filter_by(email=email.lower().strip()).first()
                if user:
                    session.delete(user)
                    count += 1
            
            session.commit()
            
            logger.info(f"Admin bulk deleted {count} users")
            return True, f"Successfully deleted {count} user(s)", count
            
        except Exception as e:
            session.rollback()
            logger.error(f"Admin bulk delete error: {str(e)}")
            return False, f"Failed to delete users: {str(e)}", 0
        finally:
            session.close()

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

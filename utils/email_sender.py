import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class EmailSender:
    """Email sender interface for sending transactional emails"""
    
    def __init__(self):
        self.provider = self._detect_provider()
        self.test_mode = os.getenv('EMAIL_TEST_MODE', 'true').lower() == 'true'
        logger.info(f"Email sender initialized with provider: {self.provider}, test_mode: {self.test_mode}")
        
        # Store last sent email for test mode
        self.last_test_email = None
    
    def _detect_provider(self) -> str:
        """Detect which email provider is configured"""
        if os.getenv('SENDGRID_API_KEY'):
            return 'sendgrid'
        elif os.getenv('RESEND_API_KEY'):
            return 'resend'
        elif os.getenv('GMAIL_CLIENT_ID'):
            return 'gmail'
        else:
            return 'none'
    
    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str = "") -> bool:
        """
        Send email using configured provider
        Returns True if sent successfully, False otherwise
        """
        try:
            # Test mode: Store email for display in UI
            if self.test_mode or self.provider == 'none':
                logger.info(f"TEST MODE - Email stored for {to_email}")
                logger.info(f"Subject: {subject}")
                
                # Extract verification link from text body
                verification_link = None
                if "http" in text_body:
                    import re
                    links = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text_body)
                    if links:
                        verification_link = links[0]
                
                self.last_test_email = {
                    'to': to_email,
                    'subject': subject,
                    'html_body': html_body,
                    'text_body': text_body,
                    'verification_link': verification_link
                }
                logger.info(f"Verification link: {verification_link}")
                return True
            
            # Production mode: Use real email provider
            if self.provider == 'sendgrid':
                return self._send_via_sendgrid(to_email, subject, html_body, text_body)
            elif self.provider == 'resend':
                return self._send_via_resend(to_email, subject, html_body, text_body)
            elif self.provider == 'gmail':
                return self._send_via_gmail(to_email, subject, html_body, text_body)
            else:
                logger.warning(f"No email provider configured. Email to {to_email} not sent.")
                return False
                
        except Exception as e:
            logger.error(f"Email send error: {str(e)}")
            return False
    
    def get_last_test_email(self):
        """Get the last email sent in test mode"""
        return self.last_test_email
    
    def _send_via_sendgrid(self, to_email: str, subject: str, html_body: str, text_body: str) -> bool:
        """Send email via SendGrid"""
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Mail
            
            api_key = os.getenv('SENDGRID_API_KEY')
            from_email = os.getenv('SENDGRID_FROM_EMAIL', 'noreply@apm-ai.com')
            
            message = Mail(
                from_email=from_email,
                to_emails=to_email,
                subject=subject,
                html_content=html_body,
                plain_text_content=text_body
            )
            
            sg = SendGridAPIClient(api_key)
            response = sg.send(message)
            
            logger.info(f"Email sent via SendGrid to {to_email}: {response.status_code}")
            return response.status_code in [200, 202]
            
        except Exception as e:
            logger.error(f"SendGrid error: {str(e)}")
            return False
    
    def _send_via_resend(self, to_email: str, subject: str, html_body: str, text_body: str) -> bool:
        """Send email via Resend"""
        try:
            import resend
            
            api_key = os.getenv('RESEND_API_KEY')
            from_email = os.getenv('RESEND_FROM_EMAIL', 'noreply@apm-ai.com')
            
            resend.api_key = api_key
            
            params = {
                "from": from_email,
                "to": [to_email],
                "subject": subject,
                "html": html_body,
                "text": text_body
            }
            
            response = resend.Emails.send(params)
            logger.info(f"Email sent via Resend to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Resend error: {str(e)}")
            return False
    
    def _send_via_gmail(self, to_email: str, subject: str, html_body: str, text_body: str) -> bool:
        """Send email via Gmail (placeholder - requires OAuth setup)"""
        logger.warning("Gmail integration not yet implemented")
        return False

def get_email_sender() -> Optional[EmailSender]:
    """Get configured email sender or None"""
    try:
        return EmailSender()
    except Exception as e:
        logger.error(f"Failed to initialize email sender: {str(e)}")
        return None

"""
Security utilities for APM-AI platform
Includes HTML sanitization, input validation, XSS protection,
CSRF protection, and session management
"""
import re
import html
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple


# Allowed HTML tags for rich text display
ALLOWED_TAGS = {
    'b', 'strong', 'i', 'em', 'u', 'p', 'br', 'hr',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'ul', 'ol', 'li',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'code', 'pre',
    'a', 'span', 'div',
    'blockquote', 'sup', 'sub'
}

# Allowed attributes for HTML tags
ALLOWED_ATTRIBUTES = {
    'a': {'href', 'title', 'target'},
    'span': {'class', 'style'},
    'div': {'class', 'style'},
    'table': {'class', 'style'},
    'td': {'colspan', 'rowspan', 'class'},
    'th': {'colspan', 'rowspan', 'class'},
    'p': {'class', 'style'},
    'code': {'class'},
    'pre': {'class'}
}

# Dangerous patterns that could indicate XSS
DANGEROUS_PATTERNS = [
    r'javascript:',
    r'vbscript:',
    r'data:text/html',
    r'on\w+\s*=',  # onclick, onerror, onload, etc.
    r'<script',
    r'</script',
    r'<iframe',
    r'<object',
    r'<embed',
    r'<form',
    r'<input',
    r'<button',
    r'expression\s*\(',
    r'url\s*\(\s*["\']?javascript',
]


def sanitize_html(content: str) -> str:
    """
    Sanitize HTML content to prevent XSS attacks while preserving safe formatting.
    
    This function:
    1. Escapes HTML entities to prevent script injection
    2. Converts safe markdown-style formatting to HTML
    3. Removes any dangerous patterns
    
    Args:
        content: Raw content that may contain HTML or markdown
        
    Returns:
        Sanitized HTML string safe for display
    """
    if not content:
        return ""
    
    # First, escape all HTML entities to neutralize any malicious content
    escaped = html.escape(content)
    
    # Check for and remove any dangerous patterns that survived escaping
    for pattern in DANGEROUS_PATTERNS:
        escaped = re.sub(pattern, '[removed]', escaped, flags=re.IGNORECASE)
    
    # Convert common markdown formatting to safe HTML
    # Bold: **text** or __text__
    escaped = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', escaped)
    escaped = re.sub(r'__(.+?)__', r'<b>\1</b>', escaped)
    
    # Italic: *text* or _text_
    escaped = re.sub(r'\*(.+?)\*', r'<i>\1</i>', escaped)
    escaped = re.sub(r'_(.+?)_', r'<i>\1</i>', escaped)
    
    # Line breaks
    escaped = escaped.replace('\n', '<br>')
    
    return escaped


def sanitize_plain_text(content: str) -> str:
    """
    Sanitize content for plain text display (no HTML allowed).
    
    Args:
        content: Raw content
        
    Returns:
        Plain text with HTML entities escaped
    """
    if not content:
        return ""
    
    return html.escape(content)


def sanitize_for_attribute(content: str) -> str:
    """
    Sanitize content for use in HTML attributes.
    More restrictive - removes quotes and special characters.
    
    Args:
        content: Raw content
        
    Returns:
        Sanitized string safe for HTML attributes
    """
    if not content:
        return ""
    
    # Escape HTML entities
    sanitized = html.escape(content, quote=True)
    
    # Remove any remaining potentially dangerous characters
    sanitized = re.sub(r'[\x00-\x1f\x7f]', '', sanitized)
    
    return sanitized


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename to prevent path traversal and injection attacks.
    
    Args:
        filename: Raw filename
        
    Returns:
        Safe filename with only alphanumeric, dash, underscore, and dot
    """
    if not filename:
        return "unnamed"
    
    # Remove path components
    filename = filename.replace('/', '').replace('\\', '').replace('..', '')
    
    # Only allow safe characters
    sanitized = re.sub(r'[^\w\-_\.]', '', filename)
    
    # Ensure not empty
    if not sanitized:
        return "unnamed"
    
    # Limit length
    if len(sanitized) > 255:
        sanitized = sanitized[:255]
    
    return sanitized


def validate_url(url: str) -> Optional[str]:
    """
    Validate and sanitize a URL.
    Only allows http and https protocols.
    
    Args:
        url: Raw URL string
        
    Returns:
        Validated URL or None if invalid
    """
    if not url:
        return None
    
    url = url.strip()
    
    # Check for dangerous protocols
    dangerous_protocols = ['javascript:', 'vbscript:', 'data:', 'file:']
    url_lower = url.lower()
    
    for protocol in dangerous_protocols:
        if url_lower.startswith(protocol):
            return None
    
    # Only allow http and https
    if not url_lower.startswith(('http://', 'https://')):
        return None
    
    return url


def sanitize_log_message(message: str) -> str:
    """
    Sanitize a message for logging, removing sensitive data patterns.
    
    Args:
        message: Log message that may contain sensitive data
        
    Returns:
        Sanitized log message
    """
    if not message:
        return ""
    
    # Patterns for sensitive data to redact
    sensitive_patterns = [
        (r'password["\']?\s*[:=]\s*["\']?[^\s"\']+', 'password=[REDACTED]'),
        (r'api[_-]?key["\']?\s*[:=]\s*["\']?[^\s"\']+', 'api_key=[REDACTED]'),
        (r'secret["\']?\s*[:=]\s*["\']?[^\s"\']+', 'secret=[REDACTED]'),
        (r'token["\']?\s*[:=]\s*["\']?[^\s"\']+', 'token=[REDACTED]'),
        (r'bearer\s+[a-zA-Z0-9\-_.]+', 'Bearer [REDACTED]'),
        (r'sk-[a-zA-Z0-9]{20,}', '[OPENAI_KEY_REDACTED]'),
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL_REDACTED]'),
    ]
    
    sanitized = message
    for pattern, replacement in sensitive_patterns:
        sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)
    
    return sanitized


# ============== CSRF Protection ==============

def generate_csrf_token() -> str:
    """
    Generate a secure CSRF token.
    
    Returns:
        A secure random token string
    """
    return secrets.token_urlsafe(32)


def validate_csrf_token(session_token: Optional[str], submitted_token: Optional[str]) -> bool:
    """
    Validate a submitted CSRF token against the session token.
    Uses constant-time comparison to prevent timing attacks.
    
    Args:
        session_token: Token stored in session
        submitted_token: Token submitted with form
        
    Returns:
        True if tokens match, False otherwise
    """
    if not session_token or not submitted_token:
        return False
    
    # Use hmac.compare_digest for constant-time comparison
    import hmac
    return hmac.compare_digest(session_token, submitted_token)


def get_or_create_csrf_token(session_state) -> str:
    """
    Get existing CSRF token from session or create a new one.
    
    Args:
        session_state: Streamlit session state object
        
    Returns:
        CSRF token string
    """
    if 'csrf_token' not in session_state:
        session_state.csrf_token = generate_csrf_token()
    return session_state.csrf_token


def rotate_csrf_token(session_state) -> str:
    """
    Rotate CSRF token after sensitive operations.
    
    Args:
        session_state: Streamlit session state object
        
    Returns:
        New CSRF token string
    """
    session_state.csrf_token = generate_csrf_token()
    return session_state.csrf_token


# ============== Session Timeout Management ==============

# Default session timeout: 30 minutes of inactivity
DEFAULT_SESSION_TIMEOUT_MINUTES = 30


def update_session_activity(session_state) -> None:
    """
    Update the last activity timestamp for the session.
    Call this on each user interaction.
    
    Args:
        session_state: Streamlit session state object
    """
    session_state.last_activity = datetime.utcnow()


def check_session_timeout(session_state, timeout_minutes: int = DEFAULT_SESSION_TIMEOUT_MINUTES) -> Tuple[bool, Optional[int]]:
    """
    Check if the session has timed out due to inactivity.
    
    Args:
        session_state: Streamlit session state object
        timeout_minutes: Session timeout in minutes (default 30)
        
    Returns:
        Tuple of (is_timed_out, remaining_minutes)
        - is_timed_out: True if session expired
        - remaining_minutes: Minutes remaining before timeout (None if expired)
    """
    if 'last_activity' not in session_state:
        # No activity recorded yet, initialize it
        session_state.last_activity = datetime.utcnow()
        return False, timeout_minutes
    
    last_activity = session_state.last_activity
    elapsed = datetime.utcnow() - last_activity
    elapsed_minutes = elapsed.total_seconds() / 60
    
    if elapsed_minutes >= timeout_minutes:
        return True, None
    
    remaining = int(timeout_minutes - elapsed_minutes)
    return False, remaining


def initialize_session_security(session_state) -> None:
    """
    Initialize session security features.
    Call this at the start of each page load.
    
    Args:
        session_state: Streamlit session state object
    """
    # Initialize CSRF token
    if 'csrf_token' not in session_state:
        session_state.csrf_token = generate_csrf_token()
    
    # Initialize session creation time
    if 'session_created_at' not in session_state:
        session_state.session_created_at = datetime.utcnow()
    
    # Initialize last activity
    if 'last_activity' not in session_state:
        session_state.last_activity = datetime.utcnow()
    
    # Initialize session fingerprint (helps detect session hijacking)
    if 'session_id' not in session_state:
        session_state.session_id = secrets.token_urlsafe(16)


def clear_session_on_logout(session_state, keys_to_preserve: Optional[list] = None) -> None:
    """
    Securely clear session data on logout.
    
    Args:
        session_state: Streamlit session state object
        keys_to_preserve: Optional list of keys to NOT clear
    """
    keys_to_preserve = keys_to_preserve or []
    
    # Get all keys to clear
    keys_to_clear = [key for key in list(session_state.keys()) 
                     if key not in keys_to_preserve]
    
    # Clear all session data
    for key in keys_to_clear:
        del session_state[key]
    
    # Re-initialize security features for the new session
    initialize_session_security(session_state)

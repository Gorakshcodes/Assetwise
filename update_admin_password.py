"""
One-time script to update admin password in production database
Run this ONCE on your published app, then delete this file
"""

from modules.auth import AuthenticationManager
from utils.email_sender import get_email_sender
import sys

def update_admin_password():
    """Update admin password to 302019"""
    
    email = "roopnath.tanwar@gmail.com"
    new_password = "302019"
    
    print(f"Updating password for {email}...")
    
    auth_manager = AuthenticationManager(email_sender=get_email_sender())
    
    # Set the new password
    success, message = auth_manager.admin_set_password(email, new_password)
    
    if success:
        print(f"✅ SUCCESS: {message}")
        print(f"✅ Admin password updated to: {new_password}")
        print(f"✅ You can now login with this password!")
        print("\n⚠️  IMPORTANT: Delete this file after running it!")
        return True
    else:
        print(f"❌ ERROR: {message}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("Admin Password Update Script")
    print("="*60)
    result = update_admin_password()
    sys.exit(0 if result else 1)

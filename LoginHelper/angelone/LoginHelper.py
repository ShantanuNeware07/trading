"""
Angel One Login Helper
Handles authentication and session management for Angel One trading platform
"""

import sys
import os
import pyotp
import logging
from json import JSONDecodeError
from typing import Dict, Optional, Any

# Add workspace root to path so config module can be found
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../../smartapi-python-main/smartapi-python-main'))

# Handle both direct script execution and module import
try:
    from .api_helper import AngelOneApiHelper
    from config.loader import config
except ImportError:
    # Fallback for direct script execution
    from LoginHelper.angelone.api_helper import AngelOneApiHelper
    from config.loader import config

logger = logging.getLogger(__name__)

# Global API instance
api = None


def get_api_instance() -> AngelOneApiHelper:
    """
    Get or create Angel One API instance
    
    Returns:
        AngelOneApiHelper: API helper instance
    """
    global api
    if api is None:
        # Try api_key first (correct name), then app_key (fallback)
        api_key = config.get("brokers.angleone.api_key")
        if not api_key:
            api_key = config.get("brokers.angleone.app_key")
        
        if not api_key:
            raise ValueError(
                "[ERROR] Angel One API key not found in config.\n"
                "Add 'api_key' to angelone section in config/default.json"
            )
        
        logger.info(f"Using API Key: {api_key[:10]}..." if len(str(api_key)) > 10 else f"Using API Key: {api_key}")
        api = AngelOneApiHelper(api_key=api_key, debug=False)
    return api


def login(user_id: Optional[str] = None, password: Optional[str] = None,
          factor2: Optional[str] = None) -> bool:
    """
    Login to Angel One and create authenticated session
    
    Args:
        user_id: User ID/Client Code (uses config if not provided)
        password: Password (uses config if not provided)
        factor2: TOTP Secret for 2FA (uses config if not provided)
        
    Returns:
        bool: True if login successful, False otherwise
    """
    try:
        # Get credentials from parameters or config
        _user_id = user_id or config.get("brokers.angleone.username")
        print(f"Using user_id: {_user_id}")
        _password = password or config.get("brokers.angleone.password")
        _factor2 = factor2 or config.get("brokers.angleone.factor2")
        
        print(f"Attempting Angel One login for user_id: {_user_id}")
        logger.info(f"Attempting Angel One login for user_id: {_user_id}")

        # Validate credentials
        if not all([_user_id, _password, _factor2]):
            missing = []
            if not _user_id:
                missing.append("user_id")
            if not _password:
                missing.append("password")
            if not _factor2:
                missing.append("factor2")
            
            error_msg = f"Angel One credentials missing: {', '.join(missing)}"
            logger.error(error_msg)
            print(f"Error: {error_msg}")
            return False

        # Generate TOTP
        try:
            otp = pyotp.TOTP(_factor2).now()
            logger.info("TOTP generated successfully")
        except Exception as e:
            logger.error(f"Failed to generate TOTP: {e}")
            print(f"Error generating OTP: {e}")
            return False

        # Get or create API instance
        api_helper = get_api_instance()

        # Perform login
        login_success = api_helper.login(_user_id, _password, otp)

        if login_success:
            logger.info("Angel One login successful")
            print("[OK] Angel One login successful")
            
            # Display session info
            session_status = api_helper.get_session_status()
            logger.info(f"Session Status: {session_status}")
            logger.info(f"Raw login response stored in api instance")
            
            print(f"\nSession Details:")
            print(f"  Client Code: {api_helper.client_code}")
            print(f"  Session Token: {'[OK]' if api_helper.session_token else '[NOT SET]'}")
            print(f"  Refresh Token: {'[OK]' if api_helper.refresh_token else '[NOT SET]'}")
            print(f"  Feed Token: {'[OK]' if api_helper.feed_token else '[NOT SET]'}")
            
            return True

        else:
            logger.error("Angel One login failed")
            print("[FAILED] Angel One login failed")
            return False

    except JSONDecodeError as e:
        error_msg = f"Angel One API returned invalid JSON response: {e}. Check API credentials or network connection."
        logger.error(error_msg)
        print(f"Error: {error_msg}")
        return False
    
    except Exception as e:
        logger.exception(f"Angel One login exception: {e}")
        print(f"Exception during login: {e}")
        return False


def logout() -> bool:
    """
    Logout from Angel One session
    
    Returns:
        bool: True if logout successful, False otherwise
    """
    try:
        api_helper = get_api_instance()
        
        if not api_helper.is_session_active:
            logger.warning("No active session to logout from")
            print("No active session")
            return False
        
        logger.info(f"Attempting logout for user: {api_helper.client_code}")
        logout_success = api_helper.logout()
        
        if logout_success:
            logger.info("Angel One logout successful")
            print("[OK] Angel One logout successful")
            return True
        else:
            logger.error("Angel One logout failed")
            print("[FAILED] Angel One logout failed")
            return False
            
    except Exception as e:
        logger.exception(f"Angel One logout exception: {e}")
        print(f"Exception during logout: {e}")
        return False


def is_logged_in() -> bool:
    """
    Check if user is currently logged in
    
    Returns:
        bool: True if logged in, False otherwise
    """
    try:
        api_helper = get_api_instance()
        return api_helper.is_session_active
    except Exception as e:
        logger.exception(f"Error checking login status: {e}")
        return False


def get_session_info() -> Optional[Dict[str, Any]]:
    """
    Get current session information
    
    Returns:
        Dict: Session information if logged in, None otherwise
    """
    try:
        api_helper = get_api_instance()
        
        if not api_helper.is_session_active:
            logger.warning("No active session")
            return None
        
        session_info = {
            "client_code": api_helper.client_code,
            "session_token": api_helper.session_token[:20] + "..." if api_helper.session_token else None,
            "refresh_token": api_helper.refresh_token[:20] + "..." if api_helper.refresh_token else None,
            "feed_token": api_helper.feed_token[:20] + "..." if api_helper.feed_token else None,
            "is_active": api_helper.is_session_active
        }
        
        logger.info(f"Session info: {session_info}")
        return session_info
        
    except Exception as e:
        logger.exception(f"Error getting session info: {e}")
        return None


def renew_session() -> bool:
    """
    Renew session tokens
    
    Returns:
        bool: True if renewal successful, False otherwise
    """
    try:
        api_helper = get_api_instance()
        
        if not api_helper.is_session_active:
            logger.warning("No active session to renew")
            return False
        
        logger.info("Attempting to renew session")
        response = api_helper.smart_connect.renewAccessToken()
        
        if response and response.get('status') == True:
            # Update tokens
            api_helper.session_token = response.get('data', {}).get('jwtToken')
            api_helper.refresh_token = response.get('data', {}).get('refreshToken')
            
            logger.info("Session renewed successfully")
            print("[OK] Session renewed successfully")
            return True
        else:
            logger.error(f"Failed to renew session: {response}")
            print("[FAILED] Failed to renew session")
            return False
            
    except Exception as e:
        logger.exception(f"Session renewal exception: {e}")
        print(f"Exception during session renewal: {e}")
        return False


def get_user_profile() -> Optional[Dict]:
    """
    Get authenticated user's profile information
    
    Returns:
        Dict: User profile data if available, None otherwise
    """
    try:
        api_helper = get_api_instance()
        
        if not api_helper.is_session_active:
            logger.warning("No active session. Please login first")
            return None
        
        logger.info("Fetching user profile")
        profile = api_helper.get_user_profile()
        
        if profile:
            logger.info(f"User profile fetched successfully")
            return profile
        else:
            logger.error("Failed to fetch user profile")
            return None
            
    except Exception as e:
        logger.exception(f"User profile fetch exception: {e}")
        return None


def get_rms_limit() -> Optional[Dict]:
    """
    Get Risk Management System (RMS) limit and available margin
    
    Returns:
        Dict: RMS limit details if available, None otherwise
    """
    try:
        api_helper = get_api_instance()
        
        if not api_helper.is_session_active:
            logger.warning("No active session. Please login first")
            return None
        
        logger.info("Fetching RMS limit")
        rms_limit = api_helper.get_rms_limit()
        
        if rms_limit:
            logger.info(f"RMS limit fetched successfully")
            logger.info(f"Available Margin: {rms_limit.get('availablemargin', 'N/A')}")
            return rms_limit
        else:
            logger.error("Failed to fetch RMS limit")
            return None
            
    except Exception as e:
        logger.exception(f"RMS limit fetch exception: {e}")
        return None


def get_api_helper() -> AngelOneApiHelper:
    """
    Get the API helper instance
    
    Returns:
        AngelOneApiHelper: The API helper instance
    """
    return get_api_instance()


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Test login
    print("\n" + "="*50)
    print("Angel One Login Helper Test")
    print("="*50 + "\n")
    
    success = login()
    
    if success:
        print("\n[OK] Login test passed")
        
        # Try to get profile
        print("\nFetching user profile...")
        profile = get_user_profile()
        if profile:
            print(f"Profile retrieved: {profile}")
        
        # Try to get RMS limit
        print("\nFetching RMS limit...")
        rms = get_rms_limit()
        if rms:
            print(f"RMS limit retrieved: {rms}")
        
        # Try to logout
        print("\nAttempting logout...")
        logout_success = logout()
        if logout_success:
            print("[OK] Logout successful")
    else:
        print("\n[FAILED] Login test failed")


import sys
import os
import pyotp
import logging
from json import JSONDecodeError

# Add workspace root to path so config module can be found
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../'))

from api_helper import ShoonyaApiPy
from config.loader import config

logger = logging.getLogger(__name__)

# Global API instance
api = ShoonyaApiPy()


def login():
    """
    Login and create Shoonya API session
    """

    try:

        user_id = config.get("shoonya.user_id")
        password = config.get("shoonya.password")
        factor2 = config.get("shoonya.factor2")
        vendor_code = config.get("shoonya.vendor_code")
        app_key = config.get("shoonya.app_key")
        imei = config.get("shoonya.imei")
        print(f"Attempting Shoonya login for user_id: {user_id}")

        if not all([user_id, password, factor2, vendor_code, app_key, imei]):
            logger.error("Shoonya credentials missing in configuration")
            return False

        otp = pyotp.TOTP(factor2).now()

        resp = api.login(
            userid=user_id,
            password=password,
            twoFA=otp,
            vendor_code=vendor_code,
            api_secret=app_key,
            imei=imei
        )

        if resp and resp.get("stat") == "Ok":

            token = resp.get("susertoken")

            if not token:
                logger.error("Login response missing token")
                return False

            api.set_session(
                userid=user_id,
                password=password,
                usertoken=token
            )

            logger.info("Shoonya login successful")
            logger.info(f"Raw login response: {resp}")
            print("Shoonya login successful")
            return True

        else:
            logger.error(f"Shoonya login failed: {resp}")
            return False

    except JSONDecodeError as e:
        logger.error(f"Shoonya API returned invalid JSON response: {e}. Check API credentials or network connection.")
        return False
    except Exception as e:

        logger.exception(f"Shoonya login exception: {e}")
        return False
    
if __name__ == "__main__":
    success = login()
    if success:
        print("Login successful")
    else:
        print("Login failed")


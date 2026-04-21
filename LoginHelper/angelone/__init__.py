"""
Angel One Trading API Package
Provides comprehensive API wrapper for Angel One trading platform
"""

from .api_helper import (
    AngelOneApiHelper,
    Order,
    OrderType,
    TransactionType,
    ProductType,
    Variety,
    Exchange,
    Duration
)

from .LoginHelper import (
    login,
    logout,
    is_logged_in,
    get_session_info,
    renew_session,
    get_user_profile,
    get_rms_limit,
    get_api_instance
)

from .angeloneapi import (
    AngelOneAPI,
    OrderStatus,
    TradeStatus,
    quick_login
)

__version__ = "1.0.0"
__author__ = "Trading System"
__all__ = [
    # API Helper Classes
    'AngelOneApiHelper',
    'AngelOneAPI',
    
    # Data Classes
    'Order',
    
    # Enumerations
    'OrderType',
    'TransactionType',
    'ProductType',
    'Variety',
    'Exchange',
    'Duration',
    'OrderStatus',
    'TradeStatus',
    
    # Login functions
    'login',
    'logout',
    'is_logged_in',
    'get_session_info',
    'renew_session',
    'get_user_profile',
    'get_rms_limit',
    'get_api_helper',
    
    # Convenience functions
    'quick_login',
]


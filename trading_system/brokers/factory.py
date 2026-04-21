"""
Broker Factory
Returns appropriate broker implementation based on configuration
"""

import logging
from typing import Optional
from .base import BrokerInterface

logger = logging.getLogger(__name__)


def get_broker(config: dict, broker_type: Optional[str] = None) -> BrokerInterface:
    """
    Factory function to get appropriate broker implementation
    
    Args:
        config: Configuration dictionary
        broker_type: Optional broker type override (shoonya, angleone)
        
    Returns:
        BrokerInterface implementation
        
    Raises:
        ValueError: If broker type unknown or config invalid
    """
    # Get broker type from parameter or config
    if broker_type is None:
        broker_type = config.get("system", {}).get("broker", "shoonya").lower()
    
    logger.info(f"Initializing broker: {broker_type}")
    
    if broker_type == "shoonya":
        from .shoonya_broker import ShoonyaBroker
        
        shoonya_config = config.get("brokers", {}).get("shoonya", {})
        if not shoonya_config:
            raise ValueError("Shoonya config not found in configuration")
        
        return ShoonyaBroker(shoonya_config)
    
    elif broker_type == "angleone":
        from .angleone_broker import AngelOneBroker
        
        angleone_config = config.get("brokers", {}).get("angleone", {})
        if not angleone_config:
            raise ValueError("AngelOne config not found in configuration")
        
        return AngelOneBroker(angleone_config)
    
    else:
        raise ValueError(f"Unknown broker type: {broker_type}")


def get_broker_name(config: dict) -> str:
    """Get current broker name from config"""
    return config.get("system", {}).get("broker", "shoonya").lower()


def is_shoonya(config: dict) -> bool:
    """Check if Shoonya is configured"""
    return get_broker_name(config) == "shoonya"


def is_angleone(config: dict) -> bool:
    """Check if AngelOne is configured"""
    return get_broker_name(config) == "angleone"


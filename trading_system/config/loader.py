"""
Configuration Loader
Loads and validates configuration with broker factory
"""

import json
import logging
from typing import Dict, Optional
from pathlib import Path
from ..brokers import get_broker

logger = logging.getLogger(__name__)


class ConfigLoader:
    """
    Load and manage configuration
    Handles broker selection and validation
    """

    def __init__(self):
        self.config = None
        self.broker_instance = None

    def load(self, config_path: str) -> Dict:
        """
        Load configuration from JSON file
        
        Args:
            config_path: Path to config JSON file
            
        Returns:
            Configuration dict
            
        Example:
            {
                "system": {
                    "broker": "shoonya",
                    "log_level": "INFO",
                    "log_file": "logs/trading.log"
                },
                "brokers": {
                    "shoonya": {
                        "userid": "ABC123",
                        "password": "****",
                        "twoFA": "Y",
                        "vendor_code": "****",
                        "api_secret": "****",
                        "imei": "****"
                    },
                    "angleone": {
                        "username": "USER123",
                        "password": "****",
                        "factor2": "****",
                        "api_key": "****"
                    }
                },
                "strategy": {
                    "name": "MAStrategy",
                    "symbol": "SBIN-EQ",
                    "exchange": "NSE",
                    "fast_ma": 9,
                    "slow_ma": 21
                },
                "risk": {
                    "max_position_size": 100000,
                    "max_positions": 10,
                    "max_daily_loss": 50000
                }
            }
        """
        try:
            config_file = Path(config_path)
            
            if not config_file.exists():
                raise FileNotFoundError(f"Config file not found: {config_path}")
            
            with open(config_file, 'r') as f:
                self.config = json.load(f)
            
            logger.info(f"Configuration loaded from {config_path}")
            self._validate_config()
            return self.config
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            raise

    def _validate_config(self):
        """Validate configuration structure"""
        required_keys = ['system', 'brokers', 'strategy', 'risk']
        
        for key in required_keys:
            if key not in self.config:
                raise ValueError(f"Missing required config section: {key}")
        
        # Validate broker selection
        broker = self.config['system'].get('broker', 'shoonya')
        if broker not in self.config['brokers']:
            raise ValueError(f"Broker '{broker}' not configured in brokers section")
        
        logger.info(f"Configuration validated. Broker: {broker}")

    def get_broker(self):
        """
        Get broker instance based on configuration
        
        Returns:
            BrokerInterface implementation (ShoonyaBroker or AngelOneBroker)
        """
        if self.broker_instance is None:
            if self.config is None:
                raise RuntimeError("Configuration not loaded. Call load() first.")
            
            self.broker_instance = get_broker(self.config, 
                                            self.config['system']['broker'])
            logger.info(f"Broker instance created: {type(self.broker_instance).__name__}")
        
        return self.broker_instance

    def get(self, section: str, key: Optional[str] = None, default=None):
        """
        Get configuration value
        
        Args:
            section: Section name (system, broker, strategy, risk)
            key: Key within section (None to get entire section)
            default: Default value if not found
            
        Returns:
            Configuration value
        """
        if self.config is None:
            return default
        
        section_data = self.config.get(section, {})
        
        if key is None:
            return section_data
        
        return section_data.get(key, default)

    def get_broker_config(self) -> Dict:
        """Get configuration for current broker"""
        if self.config is None:
            raise RuntimeError("Configuration not loaded")
        
        broker = self.config['system']['broker']
        return self.config['brokers'].get(broker, {})

    def get_strategy_config(self) -> Dict:
        """Get strategy configuration"""
        return self.get('strategy', default={})

    def get_risk_config(self) -> Dict:
        """Get risk management configuration"""
        return self.get('risk', default={})

    def switch_broker(self, broker_name: str):
        """
        Switch to different broker at runtime
        
        Args:
            broker_name: 'shoonya' or 'angleone'
        """
        if self.config is None:
            raise RuntimeError("Configuration not loaded")
        
        if broker_name not in self.config['brokers']:
            raise ValueError(f"Broker '{broker_name}' not configured")
        
        logger.info(f"Switching broker from {self.config['system']['broker']} to {broker_name}")
        self.config['system']['broker'] = broker_name
        self.broker_instance = None  # Reset broker instance
        
        # Return new broker instance
        return self.get_broker()

    def to_dict(self) -> Dict:
        """Get entire configuration as dict"""
        return self.config.copy() if self.config else {}

    @staticmethod
    def create_sample_config(output_path: str, broker: str = 'shoonya'):
        """
        Create a sample configuration file
        
        Args:
            output_path: Where to save the sample config
            broker: Default broker ('shoonya' or 'angleone')
        """
        sample_config = {
            "system": {
                "broker": broker,
                "log_level": "INFO",
                "log_file": "logs/trading.log"
            },
            "brokers": {
                "shoonya": {
                    "userid": "YOUR_USERID",
                    "password": "YOUR_PASSWORD",
                    "twoFA": "Y",
                    "vendor_code": "YOUR_VENDOR_CODE",
                    "api_secret": "YOUR_API_SECRET",
                    "imei": "YOUR_IMEI"
                },
                "angleone": {
                    "username": "YOUR_USERNAME",
                    "password": "YOUR_PASSWORD",
                    "factor2": "YOUR_2FA",
                    "api_key": "YOUR_API_KEY"
                }
            },
            "strategy": {
                "name": "MAStrategy",
                "symbol": "SBIN-EQ",
                "exchange": "NSE",
                "token": "3045",
                "timeframe": "1h",
                "fast_ma": 9,
                "slow_ma": 21,
                "min_volume": 1000
            },
            "risk": {
                "max_position_size": 100000,
                "max_positions": 10,
                "max_loss_per_trade": 5000,
                "max_daily_loss": 50000,
                "max_drawdown_percent": 10,
                "stop_loss_percent": 2,
                "take_profit_percent": 5
            }
        }
        
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output, 'w') as f:
            json.dump(sample_config, f, indent=2)
        
        logger.info(f"Sample config created: {output_path}")


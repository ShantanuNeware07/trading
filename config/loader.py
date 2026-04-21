import os
import json
import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)

class ConfigLoader:
    """
    Centralized configuration management for the institutional trading system.
    Priority: Environment Variables > Config File > Defaults
    """
    def __init__(self, config_path: str = None):
        self._config: Dict[str, Any] = {}
        # Resolve absolute path to default.json relative to this file
        base_dir = os.path.dirname(os.path.abspath(__file__))
        default_path = os.path.join(base_dir, "default.json")
        
        self.config_path = config_path or os.getenv("TRADING_CONFIG_PATH", default_path)
        self._load()

    def _load(self):
        # Determine project root (one level up from Institutional_Trading_System/config)
        project_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

        # 1. Load File (if exists)
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    file_config = json.load(f)
                    self._update_recursive(self._config, file_config)
                logger.info(f"Loaded configuration from {self.config_path}")
            except Exception as e:
                logger.error(f"Failed to load config file: {e}")

        # 2. Environment Variable Override (e.g., TRADING_API_TIMEOUT=20)
        self._override_from_env()

        # 3. Post-process: Resolve relative DB path to absolute path
        db_path = self.get("db.path")
        if db_path and not os.path.isabs(db_path):
            abs_path = os.path.join(project_root, db_path)
            self.set("db.path", abs_path)
            # Ensure DB directory exists
            os.makedirs(os.path.dirname(abs_path), exist_ok=True)

    def _update_recursive(self, base: dict, override: dict):
        for k, v in override.items():
            if isinstance(v, dict) and k in base and isinstance(base[k], dict):
                self._update_recursive(base[k], v)
            else:
                base[k] = v

    def _override_from_env(self):
        for k, v in os.environ.items():
            if k.startswith("TRADING_"):
                parts = k.replace("TRADING_", "").split("_")
                # Simple mapping for now
                pass

    def get(self, key: str, default: Any = None) -> Any:
        try:
            val = self._config
            for part in key.split("."):
                val = val[part]
            return val
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any):
        """Sets a configuration value dynamically using dot notation."""
        keys = key.split(".")
        d = self._config
        for k in keys[:-1]:
            d = d.setdefault(k, {})
        d[keys[-1]] = value

    def get_enabled_indicators(self) -> Dict[str, bool]:
        """
        Get the enabled indicators from configuration.

        Returns:
            Dict of indicator names to enabled status
        """
        indicators_config = self.get("indicators", {})
        enabled_indicators = indicators_config.get("enabled_indicators", {})

        # Normalize keys to uppercase to match registry
        normalized = {}
        for key, value in enabled_indicators.items():
            # Convert old-style keys to new-style
            if key in ["EMA5", "EMA2", "EMA20"]:
                continue  # Skip old-style EMA keys, handled by "ema"
            elif key == "RSI":
                continue  # Skip old-style RSI, handled by "rsi"
            elif key == "ATR":
                continue  # Skip old-style ATR, handled by "atr"
            elif key == "ADX":
                continue  # Skip old-style ADX, handled by "adx"
            elif key == "SMI":
                continue  # Skip old-style SMI, handled by "smi"
            elif key == "MCG":
                continue  # Skip old-style MCG, handled by "mcg"
            elif key == "RSI_DIVERGENCE":
                normalized["RSI_DIVERGENCE"] = value
            elif key == "ict_liquidity":
                normalized["ICT_LIQUIDITY"] = value
            elif key == "ict_structure":
                normalized["ICT_STRUCTURE"] = value
            else:
                normalized[key.upper()] = value

        return normalized
        self._load()
        logger.info("Configuration reloaded.")


# Singleton instance
config = ConfigLoader()


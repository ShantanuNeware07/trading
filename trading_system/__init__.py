"""
Trading System Package
Multi-broker trading platform supporting Shoonya and Angel One APIs
"""

from trading_system.config import ConfigLoader
from trading_system.brokers import get_broker, BrokerInterface, Instrument
from trading_system.strategies import StrategyBase, MAStrategy, RSIStrategy, BollingerBandStrategy
from trading_system.execution import OrderExecutor
from trading_system.risk import RiskManager
from trading_system.data import DataManager
from trading_system.persistence import TradeDatabase
from trading_system.utils import setup_logging, PerformanceTracker

__version__ = '1.0.0'
__author__ = 'Trading System'

__all__ = [
    'ConfigLoader',
    'get_broker',
    'BrokerInterface',
    'Instrument',
    'StrategyBase',
    'MAStrategy',
    'RSIStrategy',
    'BollingerBandStrategy',
    'OrderExecutor',
    'RiskManager',
    'DataManager',
    'TradeDatabase',
    'setup_logging',
    'PerformanceTracker'
]


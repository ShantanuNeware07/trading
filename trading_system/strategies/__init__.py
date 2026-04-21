"""
Strategies Package
"""

from .base import StrategyBase
from .examples import MAStrategy, RSIStrategy, BollingerBandStrategy

__all__ = ['StrategyBase', 'MAStrategy', 'RSIStrategy', 'BollingerBandStrategy']


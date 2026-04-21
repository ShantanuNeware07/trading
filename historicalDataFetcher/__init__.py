"""
Historical Data Fetcher Package
Unified interface for fetching and processing historical data from multiple trading APIs
Supports: Shoonya API, Angel One API
"""

from .base import BaseHistoricalFetcher, HistoricalDataPoint, Interval
from .angelone_fetcher import AngelOneHistoricalFetcher
from .shoonya_fetcher import ShoonyaHistoricalFetcher
from .unified_fetcher import HistoricalDataFetcher

__all__ = [
    'BaseHistoricalFetcher',
    'HistoricalDataPoint',
    'Interval',
    'AngelOneHistoricalFetcher',
    'ShoonyaHistoricalFetcher',
    'HistoricalDataFetcher',
]

__version__ = '1.0.0'


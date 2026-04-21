"""
Base class for Historical Data Fetchers
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class Interval(Enum):
    """Standard interval enumerations"""
    ONE_MINUTE = "ONE_MINUTE"
    FIVE_MINUTE = "FIVE_MINUTE"
    FIFTEEN_MINUTE = "FIFTEEN_MINUTE"
    THIRTY_MINUTE = "THIRTY_MINUTE"
    HOURLY = "HOURLY"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


@dataclass
class HistoricalDataPoint:
    """Standardized historical data point"""
    datetime: datetime
    date: str
    time: str
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    interval: str
    source: str  # 'angleone' or 'shoonya'
    raw_data: Dict[str, Any] = None  # Original API response data

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'datetime': self.datetime.strftime("%Y-%m-%d %H:%M:%S"),
            'date': self.date,
            'time': self.time,
            'symbol': self.symbol,
            'open': self.open,
            'high': self.high,
            'low': self.low,
            'close': self.close,
            'volume': self.volume,
            'interval': self.interval,
            'source': self.source
        }


class BaseHistoricalFetcher(ABC):
    """
    Abstract base class for historical data fetchers
    Defines interface for fetching historical data from trading APIs
    """

    def __init__(self, debug: bool = False):
        """
        Initialize base fetcher
        
        Args:
            debug: Enable debug logging
        """
        self.debug = debug
        self.is_initialized = False

    @abstractmethod
    def fetch(self,
              symbol: str,
              interval: Interval,
              from_date: Optional[datetime] = None,
              to_date: Optional[datetime] = None,
              **kwargs) -> Optional[List[HistoricalDataPoint]]:
        """
        Fetch historical data for a symbol
        
        Args:
            symbol: Trading symbol
            interval: Data interval (Interval enum)
            from_date: Start date (default: 30 days ago)
            to_date: End date (default: now)
            **kwargs: API-specific parameters
            
        Returns:
            List[HistoricalDataPoint]: Normalized historical data points
        """
        pass

    @abstractmethod
    def validate_credentials(self) -> bool:
        """
        Validate API credentials and connectivity
        
        Returns:
            bool: True if credentials valid, False otherwise
        """
        pass

    @staticmethod
    def normalize_data(data: List[Dict], 
                      symbol: str,
                      interval: str,
                      source: str) -> List[HistoricalDataPoint]:
        """
        Normalize raw API response to standard format
        
        Args:
            data: Raw data from API
            symbol: Trading symbol
            interval: Interval string
            source: Data source (angleone/shoonya)
            
        Returns:
            List[HistoricalDataPoint]: Normalized data
        """
        normalized = []
        
        if not data:
            return normalized
        
        for row in data:
            try:
                # Extract OHLCV data (different APIs have different field names)
                open_price = float(row.get('open') or row.get('into') or 0)
                high_price = float(row.get('high') or row.get('inth') or 0)
                low_price = float(row.get('low') or row.get('intl') or 0)
                close_price = float(row.get('close') or row.get('intc') or 0)
                volume = int(row.get('volume') or row.get('vol') or 0)
                
                # Parse timestamp
                timestamp_str = row.get('datetime') or row.get('time')
                if isinstance(timestamp_str, str):
                    # Handle various date formats
                    for fmt in ["%Y-%m-%d %H:%M:%S", "%d-%m-%Y %H:%M:%S", "%Y-%m-%dT%H:%M:%S"]:
                        try:
                            dt = datetime.strptime(timestamp_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        logger.warning(f"Could not parse timestamp: {timestamp_str}")
                        continue
                else:
                    dt = timestamp_str
                
                # Create normalized data point
                point = HistoricalDataPoint(
                    datetime=dt,
                    date=dt.strftime("%Y-%m-%d"),
                    time=dt.strftime("%H:%M:%S"),
                    symbol=symbol,
                    open=open_price,
                    high=high_price,
                    low=low_price,
                    close=close_price,
                    volume=volume,
                    interval=interval,
                    source=source,
                    raw_data=row
                )
                
                normalized.append(point)
                
            except Exception as e:
                logger.warning(f"Error normalizing data point: {e}")
                continue
        
        return normalized


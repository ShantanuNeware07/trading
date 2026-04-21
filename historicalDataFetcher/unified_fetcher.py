"""
Unified Historical Data Fetcher
Factory pattern for accessing both Angel One and Shoonya historical data
"""

from datetime import datetime
from typing import List, Optional, Union
import logging
import pandas as pd

from .base import HistoricalDataPoint, Interval
from .angelone_fetcher import AngelOneHistoricalFetcher
from .shoonya_fetcher import ShoonyaHistoricalFetcher

logger = logging.getLogger(__name__)


class HistoricalDataFetcher:
    """
    Unified interface for fetching historical data from multiple sources
    Supports: Angel One, Shoonya
    """

    def __init__(self, angleone_api_helper=None, shoonya_api=None, debug: bool = False):
        """
        Initialize unified fetcher
        
        Args:
            angleone_api_helper: AngelOneApiHelper instance (optional)
            shoonya_api: Shoonya API instance (optional)
            debug: Enable debug logging
        """
        self.debug = debug
        self.angleone_fetcher = None
        self.shoonya_fetcher = None
        
        if angleone_api_helper:
            self.angleone_fetcher = AngelOneHistoricalFetcher(angleone_api_helper, debug=debug)
            if self.angleone_fetcher.is_initialized:
                logger.info("✓ Angel One fetcher initialized")
        
        if shoonya_api:
            self.shoonya_fetcher = ShoonyaHistoricalFetcher(shoonya_api, debug=debug)
            if self.shoonya_fetcher.is_initialized:
                logger.info("✓ Shoonya fetcher initialized")

    def fetch_angleone(self,
                      symbol: str,
                      exchange: str,
                      symboltoken: str,
                      interval: Union[str, Interval],
                      from_date: Optional[datetime] = None,
                      to_date: Optional[datetime] = None) -> Optional[List[HistoricalDataPoint]]:
        """
        Fetch data from Angel One
        
        Args:
            symbol: Trading symbol
            exchange: Exchange code
            symboltoken: Symbol token
            interval: Interval (Interval enum or string)
            from_date: Start date
            to_date: End date
            
        Returns:
            List[HistoricalDataPoint]: Historical data
        """
        if not self.angleone_fetcher:
            logger.error("Angel One fetcher not initialized")
            return None
        
        if isinstance(interval, str):
            interval = Interval[interval.upper()]
        
        return self.angleone_fetcher.fetch(
            symbol=symbol,
            exchange=exchange,
            symboltoken=symboltoken,
            interval=interval,
            from_date=from_date,
            to_date=to_date
        )

    def fetch_shoonya(self,
                     exchange: str,
                     token: str,
                     interval: Union[str, Interval],
                     from_date: Optional[datetime] = None,
                     to_date: Optional[datetime] = None,
                     symbol: Optional[str] = None) -> Optional[List[HistoricalDataPoint]]:
        """
        Fetch data from Shoonya
        
        Args:
            exchange: Exchange code
            token: Token/Symbol token
            interval: Interval (Interval enum or string)
            from_date: Start date
            to_date: End date
            symbol: Trading symbol (optional)
            
        Returns:
            List[HistoricalDataPoint]: Historical data
        """
        if not self.shoonya_fetcher:
            logger.error("Shoonya fetcher not initialized")
            return None
        
        if isinstance(interval, str):
            interval = Interval[interval.upper()]
        
        return self.shoonya_fetcher.fetch(
            exchange=exchange,
            token=token,
            interval=interval,
            from_date=from_date,
            to_date=to_date,
            symbol=symbol
        )

    def get_as_dataframe(self,
                        data: List[HistoricalDataPoint]) -> Optional[pd.DataFrame]:
        """
        Convert historical data to pandas DataFrame
        
        Args:
            data: List of HistoricalDataPoint
            
        Returns:
            pd.DataFrame: DataFrame with columns: datetime, date, time, symbol, open, high, low, close, volume, interval, source
        """
        if not data:
            return None
        
        try:
            df = pd.DataFrame([point.to_dict() for point in data])
            df['datetime'] = pd.to_datetime(df['datetime'])
            df['date'] = pd.to_datetime(df['date'])
            
            # Convert numeric columns
            numeric_cols = ['open', 'high', 'low', 'close', 'volume']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            return df
            
        except Exception as e:
            logger.error(f"Error converting to DataFrame: {e}")
            return None

    def save_to_csv(self,
                    data: List[HistoricalDataPoint],
                    filename: str) -> bool:
        """
        Save historical data to CSV file
        
        Args:
            data: List of HistoricalDataPoint
            filename: Output CSV filename
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            df = self.get_as_dataframe(data)
            if df is None:
                return False
            
            df.to_csv(filename, index=False)
            logger.info(f"✓ Data saved to {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving to CSV: {e}")
            return False

    def compare_sources(self,
                       symbol: str,
                       from_date: Optional[datetime] = None,
                       to_date: Optional[datetime] = None,
                       interval: str = "DAILY") -> Optional[dict]:
        """
        Fetch and compare same data from both sources
        
        Args:
            symbol: Trading symbol
            from_date: Start date
            to_date: End date
            interval: Interval
            
        Returns:
            dict: Comparison results
        """
        if isinstance(interval, str):
            interval_obj = Interval[interval.upper()]
        else:
            interval_obj = interval
        
        results = {
            'symbol': symbol,
            'interval': interval,
            'angelone': None,
            'shoonya': None,
            'comparison': None
        }
        
        # Fetch from Angel One
        if self.angleone_fetcher and self.angleone_fetcher.is_initialized:
            try:
                # Would need symbol details (exchange, symboltoken)
                logger.info("Angel One data fetch would require symbol details")
            except Exception as e:
                logger.error(f"Error fetching Angel One data: {e}")
        
        # Fetch from Shoonya
        if self.shoonya_fetcher and self.shoonya_fetcher.is_initialized:
            try:
                # Would need exchange and token
                logger.info("Shoonya data fetch would require exchange and token")
            except Exception as e:
                logger.error(f"Error fetching Shoonya data: {e}")
        
        return results

    def get_status(self) -> dict:
        """
        Get status of all configured fetchers
        
        Returns:
            dict: Status of each fetcher
        """
        return {
            'angleone': {
                'initialized': self.angleone_fetcher and self.angleone_fetcher.is_initialized,
                'validated': self.angleone_fetcher.validate_credentials() if self.angleone_fetcher else False
            },
            'shoonya': {
                'initialized': self.shoonya_fetcher and self.shoonya_fetcher.is_initialized,
                'validated': self.shoonya_fetcher.validate_credentials() if self.shoonya_fetcher else False
            }
        }


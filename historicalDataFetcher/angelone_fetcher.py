"""
Angel One Historical Data Fetcher
"""

from datetime import datetime, timedelta
from typing import List, Optional
import logging

from .base import BaseHistoricalFetcher, HistoricalDataPoint, Interval

logger = logging.getLogger(__name__)


class AngelOneHistoricalFetcher(BaseHistoricalFetcher):
    """
    Fetches historical data from Angel One API
    Integrates with AngelOneApiHelper from LoginHelper
    """

    def __init__(self, api_helper, debug: bool = False):
        """
        Initialize Angel One fetcher
        
        Args:
            api_helper: AngelOneApiHelper instance (must be logged in)
            debug: Enable debug logging
        """
        super().__init__(debug=debug)
        self.api_helper = api_helper
        self.is_initialized = api_helper and api_helper.is_session_active
        
        if not self.is_initialized:
            logger.warning("AngelOneApiHelper is not initialized or session not active")

    def validate_credentials(self) -> bool:
        """
        Validate Angel One session
        
        Returns:
            bool: True if session active, False otherwise
        """
        if not self.api_helper:
            logger.error("AngelOneApiHelper not provided")
            return False
        
        if not self.api_helper.is_session_active:
            logger.error("Angel One session not active")
            return False
        
        logger.info("✓ Angel One session validated")
        return True

    def fetch(self,
              symbol: str,
              exchange: str,
              symboltoken: str,
              interval: Interval,
              from_date: Optional[datetime] = None,
              to_date: Optional[datetime] = None,
              **kwargs) -> Optional[List[HistoricalDataPoint]]:
        """
        Fetch historical candle data from Angel One
        
        Args:
            symbol: Trading symbol (e.g., "SBIN-EQ")
            exchange: Exchange code (NSE, BSE, NSEFO, etc.)
            symboltoken: Symbol token from Angel One
            interval: Data interval (Interval enum)
            from_date: Start date (default: 30 days ago)
            to_date: End date (default: now)
            **kwargs: Additional parameters
            
        Returns:
            List[HistoricalDataPoint]: Historical data points
        """
        try:
            if not self.validate_credentials():
                return None
            
            # Set default dates
            if to_date is None:
                to_date = datetime.now()
            if from_date is None:
                from_date = to_date - timedelta(days=30)
            
            # Format dates for Angel One API
            from_date_str = from_date.strftime("%Y-%m-%d %H:%M:%S")
            to_date_str = to_date.strftime("%Y-%m-%d %H:%M:%S")
            
            logger.info(f"Fetching Angel One data: {symbol} ({interval.value}) "
                       f"from {from_date_str} to {to_date_str}")
            
            # Fetch candle data
            raw_data = self.api_helper.get_candle_data(
                exchange=exchange,
                tradingsymbol=symbol,
                symboltoken=symboltoken,
                interval=interval.value,
                from_date=from_date_str,
                to_date=to_date_str
            )
            
            if not raw_data:
                logger.warning(f"No data returned for {symbol}")
                return []
            
            # Normalize data
            normalized = self.normalize_data(
                data=raw_data,
                symbol=symbol,
                interval=interval.value,
                source='angleone'
            )
            
            logger.info(f"✓ Fetched {len(normalized)} candles for {symbol}")
            return normalized
            
        except Exception as e:
            logger.exception(f"Error fetching Angel One data for {symbol}: {e}")
            return None

    def fetch_multiple_symbols(self,
                               symbols: List[dict],
                               interval: Interval,
                               from_date: Optional[datetime] = None,
                               to_date: Optional[datetime] = None) -> Optional[dict]:
        """
        Fetch historical data for multiple symbols
        
        Args:
            symbols: List of dicts with keys: symbol, exchange, symboltoken
                    Example: [{"symbol": "SBIN-EQ", "exchange": "NSE", "symboltoken": "3045"}, ...]
            interval: Data interval
            from_date: Start date
            to_date: End date
            
        Returns:
            dict: Dictionary where key=symbol, value=List[HistoricalDataPoint]
        """
        results = {}
        
        for sym_info in symbols:
            try:
                symbol = sym_info.get('symbol')
                exchange = sym_info.get('exchange')
                symboltoken = sym_info.get('symboltoken')
                
                if not all([symbol, exchange, symboltoken]):
                    logger.warning(f"Incomplete symbol info: {sym_info}")
                    continue
                
                data = self.fetch(
                    symbol=symbol,
                    exchange=exchange,
                    symboltoken=symboltoken,
                    interval=interval,
                    from_date=from_date,
                    to_date=to_date
                )
                
                results[symbol] = data if data else []
                
            except Exception as e:
                logger.error(f"Error fetching {sym_info.get('symbol')}: {e}")
                results[sym_info.get('symbol')] = None
        
        return results

    def get_latest_data(self,
                       symbol: str,
                       exchange: str,
                       symboltoken: str,
                       interval: Interval,
                       bars: int = 100) -> Optional[List[HistoricalDataPoint]]:
        """
        Get latest N bars of data
        
        Args:
            symbol: Trading symbol
            exchange: Exchange code
            symboltoken: Symbol token
            interval: Data interval
            bars: Number of bars to fetch
            
        Returns:
            List[HistoricalDataPoint]: Latest bars
        """
        # Estimate date range based on interval and bars
        if interval == Interval.DAILY:
            days_back = bars
        elif interval == Interval.HOURLY:
            days_back = bars / 24
        elif interval == Interval.FIFTEEN_MINUTE:
            days_back = bars / 96  # 16 candles per day
        elif interval == Interval.FIVE_MINUTE:
            days_back = bars / 288  # 288 candles per day
        elif interval == Interval.ONE_MINUTE:
            days_back = bars / 1440  # 1440 candles per day
        else:
            days_back = 30
        
        to_date = datetime.now()
        from_date = to_date - timedelta(days=max(1, int(days_back) + 1))
        
        data = self.fetch(
            symbol=symbol,
            exchange=exchange,
            symboltoken=symboltoken,
            interval=interval,
            from_date=from_date,
            to_date=to_date
        )
        
        # Return only latest N bars
        if data and len(data) > bars:
            return data[-bars:]
        return data


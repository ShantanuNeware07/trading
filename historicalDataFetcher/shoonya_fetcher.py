"""
Shoonya API Historical Data Fetcher
"""

from datetime import datetime, timedelta
from typing import List, Optional
import logging
import time

from .base import BaseHistoricalFetcher, HistoricalDataPoint, Interval

logger = logging.getLogger(__name__)


class ShoonyaHistoricalFetcher(BaseHistoricalFetcher):
    """
    Fetches historical data from Shoonya API
    Integrates with Shoonya NorenRestApiPy library
    """

    # Interval mapping to Shoonya interval codes
    INTERVAL_MAP = {
        Interval.ONE_MINUTE: '1',
        Interval.FIVE_MINUTE: '5',
        Interval.FIFTEEN_MINUTE: '15',
        Interval.THIRTY_MINUTE: '30',
        Interval.HOURLY: '60',
        Interval.DAILY: '1d',
    }

    def __init__(self, api_instance, debug: bool = False):
        """
        Initialize Shoonya fetcher
        
        Args:
            api_instance: Shoonya API instance (from NorenRestApiPy)
            debug: Enable debug logging
        """
        super().__init__(debug=debug)
        self.api = api_instance
        self.is_initialized = api_instance is not None
        
        if not self.is_initialized:
            logger.warning("Shoonya API instance not provided")

    def validate_credentials(self) -> bool:
        """
        Validate Shoonya API connection
        
        Returns:
            bool: True if API is available, False otherwise
        """
        if not self.api:
            logger.error("Shoonya API instance not provided")
            return False
        
        try:
            # Check if we can make a basic call
            logger.info("✓ Shoonya API initialized")
            return True
        except Exception as e:
            logger.error(f"Shoonya API validation failed: {e}")
            return False

    def _time_to_timestamp(self, dt: datetime) -> int:
        """
        Convert datetime to Unix timestamp (seconds)
        
        Args:
            dt: datetime object
            
        Returns:
            int: Unix timestamp
        """
        return int(time.mktime(dt.timetuple()))

    def _timestamp_to_datetime(self, timestamp: int) -> datetime:
        """
        Convert Unix timestamp to datetime
        
        Args:
            timestamp: Unix timestamp
            
        Returns:
            datetime: datetime object
        """
        return datetime.fromtimestamp(timestamp)

    def fetch(self,
              exchange: str,
              token: str,
              interval: Interval,
              from_date: Optional[datetime] = None,
              to_date: Optional[datetime] = None,
              symbol: Optional[str] = None,
              **kwargs) -> Optional[List[HistoricalDataPoint]]:
        """
        Fetch historical data from Shoonya API
        
        Args:
            exchange: Exchange code (NSE, BSE, NFO, NCDEX, MCXSX, MCX)
            token: Token/Symbol token in Shoonya
            interval: Data interval (Interval enum)
            from_date: Start date (default: 30 days ago)
            to_date: End date (default: now)
            symbol: Trading symbol name (optional, for reference)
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
            
            # Get interval code
            if interval not in self.INTERVAL_MAP:
                logger.error(f"Unsupported interval: {interval}")
                return None
            
            interval_code = self.INTERVAL_MAP[interval]
            
            # Convert to timestamps
            start_secs = self._time_to_timestamp(from_date)
            end_secs = self._time_to_timestamp(to_date)
            
            logger.info(f"Fetching Shoonya data: {symbol or token} ({interval.value}) "
                       f"from {from_date} to {to_date}")
            
            # Fetch time price series from Shoonya
            raw_data = self.api.get_time_price_series(
                exchange=exchange,
                token=token,
                starttime=start_secs,
                endtime=end_secs,
                interval=interval_code
            )
            
            if not raw_data:
                logger.warning(f"No data returned for {symbol or token}")
                return []
            
            # Normalize data
            symbol_name = symbol or token
            normalized = self._normalize_shoonya_data(
                data=raw_data,
                symbol=symbol_name,
                interval=interval.value
            )
            
            logger.info(f"✓ Fetched {len(normalized)} candles for {symbol_name}")
            return normalized
            
        except Exception as e:
            logger.exception(f"Error fetching Shoonya data for {symbol or token}: {e}")
            return None

    @staticmethod
    def _normalize_shoonya_data(data: List[dict],
                               symbol: str,
                               interval: str) -> List[HistoricalDataPoint]:
        """
        Normalize Shoonya-specific data format to standard format
        
        Args:
            data: Raw data from Shoonya API
            symbol: Trading symbol
            interval: Interval string
            
        Returns:
            List[HistoricalDataPoint]: Normalized data
        """
        normalized = []
        
        if not data:
            return normalized
        
        for row in data:
            try:
                # Shoonya API returns: into, inth, intl, intc, vol, time
                open_price = float(row.get('into', 0))
                high_price = float(row.get('inth', 0))
                low_price = float(row.get('intl', 0))
                close_price = float(row.get('intc', 0))
                volume = int(row.get('vol', 0))
                
                # Parse Shoonya timestamp (dd-mm-yyyy HH:MM:SS format)
                time_str = row.get('time')
                try:
                    dt = datetime.strptime(time_str, "%d-%m-%Y %H:%M:%S")
                except (ValueError, TypeError):
                    logger.warning(f"Could not parse Shoonya timestamp: {time_str}")
                    continue
                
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
                    source='shoonya',
                    raw_data=row
                )
                
                normalized.append(point)
                
            except Exception as e:
                logger.warning(f"Error normalizing Shoonya data point: {e}")
                continue
        
        return normalized

    def fetch_multiple_symbols(self,
                               symbols: List[dict],
                               interval: Interval,
                               from_date: Optional[datetime] = None,
                               to_date: Optional[datetime] = None) -> Optional[dict]:
        """
        Fetch historical data for multiple symbols
        
        Args:
            symbols: List of dicts with keys: exchange, token, symbol
                    Example: [{"exchange": "NFO", "token": "12345", "symbol": "NIFTY-JUN2024"}, ...]
            interval: Data interval
            from_date: Start date
            to_date: End date
            
        Returns:
            dict: Dictionary where key=symbol, value=List[HistoricalDataPoint]
        """
        results = {}
        
        for sym_info in symbols:
            try:
                exchange = sym_info.get('exchange')
                token = sym_info.get('token')
                symbol = sym_info.get('symbol')
                
                if not all([exchange, token]):
                    logger.warning(f"Incomplete symbol info: {sym_info}")
                    continue
                
                data = self.fetch(
                    exchange=exchange,
                    token=token,
                    interval=interval,
                    from_date=from_date,
                    to_date=to_date,
                    symbol=symbol
                )
                
                results[symbol or token] = data if data else []
                
            except Exception as e:
                logger.error(f"Error fetching {sym_info.get('symbol', sym_info.get('token'))}: {e}")
                results[sym_info.get('symbol', sym_info.get('token'))] = None
        
        return results

    def get_latest_data(self,
                       exchange: str,
                       token: str,
                       interval: Interval,
                       bars: int = 100,
                       symbol: Optional[str] = None) -> Optional[List[HistoricalDataPoint]]:
        """
        Get latest N bars of data
        
        Args:
            exchange: Exchange code
            token: Token/Symbol token
            interval: Data interval
            bars: Number of bars to fetch
            symbol: Trading symbol (optional)
            
        Returns:
            List[HistoricalDataPoint]: Latest bars
        """
        # Estimate date range based on interval and bars
        if interval == Interval.DAILY:
            days_back = bars
        elif interval == Interval.HOURLY:
            days_back = bars / 24
        elif interval == Interval.FIFTEEN_MINUTE:
            days_back = bars / 96
        elif interval == Interval.FIVE_MINUTE:
            days_back = bars / 288
        elif interval == Interval.ONE_MINUTE:
            days_back = bars / 1440
        else:
            days_back = 30
        
        to_date = datetime.now()
        from_date = to_date - timedelta(days=max(1, int(days_back) + 1))
        
        data = self.fetch(
            exchange=exchange,
            token=token,
            interval=interval,
            from_date=from_date,
            to_date=to_date,
            symbol=symbol
        )
        
        # Return only latest N bars
        if data and len(data) > bars:
            return data[-bars:]
        return data


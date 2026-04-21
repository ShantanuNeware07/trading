"""
Data Manager
Handles historical data fetching, caching, and broker-driven symbol resolution
"""

import csv
import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class DataManager:
    """
    Manage historical and real-time market data.
    The broker remains the source of truth, but DataManager normalizes caching and lookup flow.
    """

    def __init__(self, broker, cache_dir: str = 'data/cache'):
        self.broker = broker
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        logger.info("DataManager initialized with cache at %s", cache_dir)

    def get_cache_file(
        self,
        symbol: str,
        interval: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Path:
        """Get cache file path for a specific symbol, interval, and date window"""
        safe_symbol = symbol.replace('|', '_').replace(':', '_').replace('/', '_')
        window = f"{self._format_cache_key(start_date)}_{self._format_cache_key(end_date)}"
        digest = hashlib.md5(window.encode('utf-8')).hexdigest()[:10]
        return self.cache_dir / f"{safe_symbol}_{interval}_{digest}.json"

    def load_cached_data(
        self,
        symbol: str,
        interval: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        max_age_hours: int = 24,
    ) -> Optional[List[Dict]]:
        """Load data from cache if recent enough"""
        cache_file = self.get_cache_file(symbol, interval, start_date, end_date)
        if not cache_file.exists():
            return None

        age_hours = (
            datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
        ).total_seconds() / 3600
        if age_hours > max_age_hours:
            logger.info("Cache stale for %s (%0.1fh old)", symbol, age_hours)
            return None

        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info("Loaded %s candles from cache: %s %s", len(data), symbol, interval)
            return data
        except Exception as e:
            logger.error("Error loading cache: %s", e)
            return None

    def save_cache(
        self,
        symbol: str,
        interval: str,
        data: List[Dict],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ):
        """Save data to cache"""
        cache_file = self.get_cache_file(symbol, interval, start_date, end_date)
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            logger.info("Saved %s candles to cache: %s %s", len(data), symbol, interval)
        except Exception as e:
            logger.error("Error saving cache: %s", e)

    async def resolve_instrument(self, symbol: str, exchange: str) -> Optional[Dict]:
        """Resolve a symbol/token pair through the active broker"""
        try:
            return await self.broker.search_symbol(symbol, exchange)
        except Exception as e:
            logger.error("Error resolving symbol %s on %s: %s", symbol, exchange, e)
            return None

    async def get_historical_data(
        self,
        symbol: str,
        exchange: str,
        interval: str,
        start_date: datetime,
        end_date: datetime,
        use_cache: bool = True,
        token: Optional[str] = None,
    ) -> List[Dict]:
        """Get historical data with caching support"""
        try:
            if use_cache:
                cached = self.load_cached_data(symbol, interval, start_date, end_date, max_age_hours=24)
                if cached is not None:
                    return cached

            logger.info(
                "Fetching %s data for %s from %s to %s",
                interval,
                symbol,
                start_date,
                end_date,
            )
            data = await self.broker.get_historical_data(
                symbol=symbol,
                exchange=exchange,
                interval=interval,
                start_date=start_date,
                end_date=end_date,
                token=token,
            )

            normalized = data or []
            if normalized:
                self.save_cache(symbol, interval, normalized, start_date, end_date)
            return normalized

        except Exception as e:
            logger.error("Error fetching historical data: %s", e)
            return []

    async def get_ltp(self, symbol: str, exchange: str, token: Optional[str] = None) -> float:
        """Get last traded price"""
        try:
            return await self.broker.get_ltp(symbol, exchange, token=token)
        except Exception as e:
            logger.error("Error getting LTP: %s", e)
            return 0.0

    async def get_option_chain(
        self,
        symbol: str,
        exchange: Optional[str] = None,
        expiry: Optional[str] = None,
    ) -> List[Dict]:
        """Get option chain data"""
        try:
            return await self.broker.get_option_chain(symbol, exchange=exchange, expiry=expiry)
        except Exception as e:
            logger.error("Error getting option chain: %s", e)
            return []

    def export_to_csv(self, data: List[Dict], output_file: str):
        """Export data to CSV"""
        if not data:
            logger.warning("No data to export")
            return

        try:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=data[0].keys())
                writer.writeheader()
                writer.writerows(data)

            logger.info("Exported %s records to %s", len(data), output_file)
        except Exception as e:
            logger.error("Error exporting to CSV: %s", e)

    def clear_cache(self, symbol: Optional[str] = None, interval: Optional[str] = None):
        """Clear cache files"""
        if symbol and interval:
            pattern = f"{symbol.replace('|', '_').replace(':', '_')}_{interval}_*.json"
        elif symbol:
            pattern = f"{symbol.replace('|', '_').replace(':', '_')}_*.json"
        else:
            pattern = "*.json"

        for cache_file in self.cache_dir.glob(pattern):
            cache_file.unlink(missing_ok=True)

        logger.info("Cleared cache pattern: %s", pattern)

    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        cache_files = list(self.cache_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in cache_files) / 1024 / 1024
        return {
            'cache_dir': str(self.cache_dir),
            'files_count': len(cache_files),
            'total_size_mb': total_size,
            'last_modified': max((f.stat().st_mtime for f in cache_files), default=0),
        }

    def _format_cache_key(self, value: Optional[datetime]) -> str:
        """Format a cache key segment"""
        if value is None:
            return "na"
        if isinstance(value, datetime):
            return value.strftime("%Y%m%d%H%M")
        return str(value)

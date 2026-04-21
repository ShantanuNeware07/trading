"""
Trading System - Main Entry Point
Orchestrates config -> broker -> strategy -> risk -> execution -> persistence
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, Optional

# Add parent directory to path for imports to work when running directly
sys.path.insert(0, str(Path(__file__).parent.parent))

from trading_system.config import ConfigLoader
from trading_system.execution import OrderExecutor
from trading_system.data import DataManager
from trading_system.persistence import TradeDatabase
from trading_system.risk import RiskManager
from trading_system.strategies import (
    BollingerBandStrategy,
    MAStrategy,
    RSIStrategy,
    StrategyBase,
)
from trading_system.utils import PerformanceTracker, format_currency, setup_logging

logger = logging.getLogger(__name__)


class TradingSystem:
    """
    Main Trading System.
    Keeps broker-specific implementations separate, but routes them through one config-driven runtime.
    """

    STRATEGY_MAP = {
        'MAStrategy': MAStrategy,
        'RSIStrategy': RSIStrategy,
        'BollingerBandStrategy': BollingerBandStrategy,
    }

    def __init__(self, config_path: str = 'config/default.json'):
        self.config_loader = ConfigLoader()
        self.config = self.config_loader.load(config_path)

        log_level = self.config['system'].get('log_level', 'INFO')
        log_file = self.config['system'].get('log_file', 'logs/trading.log')
        setup_logging(log_level, log_file)

        logger.info("=" * 60)
        logger.info("TRADING SYSTEM STARTUP")
        logger.info("Broker: %s", self.config['system']['broker'])
        logger.info("=" * 60)

        self.broker = self.config_loader.get_broker()
        self.database = TradeDatabase()
        self.executor = OrderExecutor(self.broker, database=self.database)
        self.risk_manager = RiskManager(self.config.get('risk', {}))
        self.data_manager = DataManager(self.broker)
        self.performance_tracker = PerformanceTracker()

        self.is_running = False
        self.strategy: Optional[StrategyBase] = None
        self.active_instrument: Optional[Dict] = None

    async def initialize(self):
        """Initialize and connect broker"""
        try:
            logger.info("Connecting to broker...")
            connected = await self.broker.connect()
            if not connected:
                logger.error("[FAIL] Broker login failed")
                return False

            logger.info("[OK] Connected to broker")
            self.active_instrument = await self.resolve_strategy_instrument()
            if self.active_instrument:
                logger.info(
                    "Resolved instrument: %s %s (%s)",
                    self.active_instrument.get('exchange'),
                    self.active_instrument.get('symbol'),
                    self.active_instrument.get('token'),
                )
            return True
        except Exception as e:
            logger.error("[FAIL] Failed to connect: %s", e)
            logger.info("Note: Broker connection requires valid credentials in config/default.json")
            return False

    async def shutdown(self):
        """Shutdown system"""
        try:
            logger.info("Shutting down...")
            if self.strategy and self.strategy.is_running:
                await self.strategy.stop()
            await self.broker.disconnect()
            self.is_running = False
            logger.info("[OK] System shutdown complete")
        except Exception as e:
            logger.error("Error during shutdown: %s", e)

    async def resolve_strategy_instrument(self) -> Optional[Dict]:
        """Resolve the configured strategy symbol through the active broker"""
        strategy_config = self.config.get('strategy', {})
        symbol = strategy_config.get('symbol')
        exchange = strategy_config.get('exchange', 'NSE')
        token = strategy_config.get('token')

        if not symbol:
            return None

        if token:
            return {
                'symbol': symbol,
                'exchange': exchange,
                'token': token,
            }

        instrument = await self.data_manager.resolve_instrument(symbol, exchange)
        if instrument:
            strategy_config['token'] = instrument.get('token', '')
        return instrument

    def create_strategy(self, strategy_name: str) -> Optional[StrategyBase]:
        """Create strategy instance and connect it to the orchestrator"""
        try:
            strategy_class = self.STRATEGY_MAP.get(strategy_name)
            if strategy_class is None:
                logger.error("Unknown strategy: %s", strategy_name)
                return None

            strategy_config = self.config.get('strategy', {}).copy()
            if self.active_instrument:
                strategy_config['token'] = self.active_instrument.get('token', strategy_config.get('token', ''))
                strategy_config['symbol'] = self.active_instrument.get('symbol', strategy_config.get('symbol', ''))
                strategy_config['exchange'] = self.active_instrument.get('exchange', strategy_config.get('exchange', 'NSE'))

            strategy = strategy_class(self.broker, strategy_config)
            strategy.set_signal_handler(self.handle_signal)
            return strategy
        except Exception as e:
            logger.error("Error creating strategy: %s", e)
            return None

    async def handle_signal(self, signal: Dict):
        """Central signal routing: persist -> risk-check -> execute"""
        try:
            symbol = signal.get('symbol') or self.config['strategy'].get('symbol')
            exchange = signal.get('exchange') or self.config['strategy'].get('exchange', 'NSE')
            side = str(signal.get('side', '')).upper()
            quantity = int(signal.get('quantity') or self.config['strategy'].get('quantity', 1))
            token = signal.get('token') or self.config['strategy'].get('token', '')
            price = float(signal.get('price') or 0)

            self.database.add_signal({
                'symbol': symbol,
                'signal': signal.get('signal', 'UNSPECIFIED'),
                'side': side,
                'price': price,
                'confidence': signal.get('confidence', 0),
            })

            if not self.config['system'].get('execute_signals', False):
                logger.info(
                    "Signal recorded but not executed because system.execute_signals is disabled: %s",
                    signal,
                )
                return

            instrument = self.active_instrument
            if not instrument or instrument.get('symbol') != symbol or instrument.get('exchange') != exchange:
                instrument = await self.data_manager.resolve_instrument(symbol, exchange)

            if instrument:
                self.active_instrument = instrument
                symbol = instrument.get('symbol', symbol)
                token = instrument.get('token', token)

            if not token:
                logger.warning("Skipping execution because no token could be resolved for %s", symbol)
                return

            if price <= 0:
                price = await self.data_manager.get_ltp(symbol, exchange, token=token)

            positions = await self.broker.get_positions()
            can_trade, reason = self.risk_manager.can_place_trade(side, quantity, price, positions)
            if not can_trade:
                logger.warning("Risk manager blocked signal %s: %s", signal.get('signal'), reason)
                return

            result = await self.executor.execute_trade(
                symbol=symbol,
                exchange=exchange,
                token=token,
                side=side,
                quantity=quantity,
                price=price,
                order_type=str(signal.get('order_type', 'MARKET')).upper(),
            )

            if result.is_success():
                logger.info("Signal executed successfully: %s", result.to_dict())
            else:
                logger.error("Signal execution failed: %s", result.message)

        except Exception as e:
            logger.exception("Error handling signal: %s", e)

    async def run_strategy(self, strategy_name: str = 'MAStrategy', duration_minutes: int = 0):
        """Run a strategy through the broker-managed runtime"""
        try:
            if not await self.broker.is_connected():
                initialized = await self.initialize()
                if not initialized:
                    return

            self.strategy = self.create_strategy(strategy_name)
            if not self.strategy:
                logger.error("Failed to create strategy")
                return

            self.is_running = True
            logger.info("[INFO] Starting strategy: %s", strategy_name)

            if duration_minutes > 0:
                await asyncio.wait_for(
                    self.strategy.start(),
                    timeout=duration_minutes * 60,
                )
            else:
                await self.strategy.start()

        except asyncio.TimeoutError:
            logger.info("Strategy stopped after %s minutes", duration_minutes)
        except Exception as e:
            logger.exception("Error running strategy: %s", e)
        finally:
            if self.strategy:
                await self.strategy.stop()
            await self.shutdown()

    async def backtest(self, symbol: str, start_date: str, end_date: str):
        """Simple broker-backed historical data load for manual strategy review"""
        from datetime import datetime as dt

        try:
            logger.info("Starting backtest: %s from %s to %s", symbol, start_date, end_date)

            instrument = await self.data_manager.resolve_instrument(
                symbol,
                self.config['strategy'].get('exchange', 'NSE'),
            )
            token = (instrument or {}).get('token') or self.config['strategy'].get('token')
            exchange = (instrument or {}).get('exchange') or self.config['strategy'].get('exchange', 'NSE')

            candles = await self.data_manager.get_historical_data(
                symbol=(instrument or {}).get('symbol', symbol),
                exchange=exchange,
                interval=self.config['strategy'].get('timeframe', '1h'),
                start_date=dt.fromisoformat(start_date),
                end_date=dt.fromisoformat(end_date),
                token=token,
            )

            logger.info("[OK] Loaded %s candles", len(candles))
            if candles:
                logger.info("First candle: %s", candles[0])
                logger.info("Last candle: %s", candles[-1])

        except Exception as e:
            logger.error("Backtest error: %s", e)

    async def get_positions(self):
        """Get all open positions"""
        try:
            positions = await self.broker.get_positions()
            if not positions:
                logger.info("No open positions")
                return

            logger.info("[POSITIONS] Open Positions (%s):", len(positions))
            for pos in positions:
                mtm_str = f"{pos.mtm:+.2f}" if pos.mtm else "N/A"
                logger.info(
                    "  %s: %+d @ %.2f | MTM: %s",
                    pos.symbol,
                    pos.qty,
                    pos.avg_price,
                    mtm_str,
                )

            health = self.risk_manager.check_portfolio_health(
                positions,
                account_equity=self.config.get('risk', {}).get('account_equity', 100000),
            )
            logger.info(
                "Portfolio Status: %s | Exposure: %.1f%%",
                health['status'],
                health['exposure_percent'],
            )
        except Exception as e:
            logger.error("Error getting positions: %s", e)

    def print_performance(self):
        """Print today's performance"""
        try:
            stats = self.database.get_today_stats()
            logger.info("=" * 50)
            logger.info("TODAY'S PERFORMANCE")
            logger.info("=" * 50)
            logger.info(
                "Trades: %s (W: %s | L: %s)",
                stats['total_trades'],
                stats['winning_trades'],
                stats['losing_trades'],
            )
            logger.info("Total PnL: %s", format_currency(stats['total_pnl']))
            if stats['total_trades'] > 0:
                logger.info("Win Rate: %.1f%%", stats['win_rate'])
            logger.info("=" * 50)
        except Exception as e:
            logger.error("Error getting performance: %s", e)

    def switch_broker(self, broker_name: str):
        """Switch to a different broker system at runtime"""
        try:
            logger.info("Switching broker to %s...", broker_name)
            self.broker = self.config_loader.switch_broker(broker_name)
            self.executor.broker = self.broker
            self.data_manager.broker = self.broker
            self.active_instrument = None
            logger.info("[OK] Switched to %s. Re-run initialize() before trading.", broker_name)
        except Exception as e:
            logger.error("[FAIL] Error switching broker: %s", e)


async def main():
    """Main entry point - example usage"""
    system = TradingSystem('config/default.json')

    if not await system.initialize():
        logger.error("Failed to initialize system")
        return

    try:
        await system.backtest('SBIN-EQ', '2026-01-01', '2026-01-31')
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    except Exception as e:
        logger.exception("Error in main: %s", e)
    finally:
        await system.shutdown()


if __name__ == '__main__':
    asyncio.run(main())

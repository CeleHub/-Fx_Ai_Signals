import logging
import time
from typing import Optional, Dict
from config import config
from parser import ParsedSignal

logger = logging.getLogger("MT5Trader")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


class BaseTrader:
    def open_order(self, signal: ParsedSignal, lot_size: float) -> Optional[int]:
        raise NotImplementedError

    def modify_order(self, signal: ParsedSignal) -> bool:
        raise NotImplementedError

    def close_order(self, signal: ParsedSignal) -> bool:
        raise NotImplementedError


class DryRunTrader(BaseTrader):
    """
    Simulated trader for testing on Mac/Linux or without a live MT5 connection.
    Maintains a simulated order book in memory.
    """
    def __init__(self):
        self.simulated_positions: Dict[str, dict] = {}
        self.ticket_counter = 100000
        logger.info("⚡ [DRY-RUN] Trader initialized in simulation mode. No real orders will be placed.")

    def open_order(self, signal: ParsedSignal, lot_size: float) -> Optional[int]:
        self.ticket_counter += 1
        ticket = self.ticket_counter
        
        entry = signal.entry_price or 4170.00
        sl = signal.execution_sl
        tp = signal.execution_tp
        
        self.simulated_positions[signal.symbol] = {
            "ticket": ticket,
            "symbol": signal.symbol,
            "type": signal.order_type,
            "lot": lot_size,
            "entry": entry,
            "sl": sl,
            "tp": tp,
            "open_time": time.time(),
        }
        
        logger.info(
            f"✅ [DRY-RUN] OPENED {signal.order_type} #{ticket} on {signal.symbol} | "
            f"Lot: {lot_size} | Entry: {entry} | SL: {sl} | TP: {tp}"
        )
        return ticket

    def modify_order(self, signal: ParsedSignal) -> bool:
        pos = self.simulated_positions.get(signal.symbol)
        if not pos:
            logger.warning(f"⚠️ [DRY-RUN] No open position found for {signal.symbol} to modify SL/TP.")
            return False
        
        # In SL/TP update, signal might not carry order_type, so we inherit from open position
        order_type = pos.get("type", "BUY")
        new_sl = None
        if signal.sl_min is not None:
            new_sl = min(signal.sl_min, signal.sl_max) if order_type == "BUY" else max(signal.sl_min, signal.sl_max)
        
        new_tp = None
        if signal.tp_min is not None:
            new_tp = min(signal.tp_min, signal.tp_max) if order_type == "BUY" else max(signal.tp_min, signal.tp_max)

        if new_sl is not None:
            pos["sl"] = new_sl
        if new_tp is not None:
            pos["tp"] = new_tp

        logger.info(
            f"🔄 [DRY-RUN] MODIFIED #{pos['ticket']} {signal.symbol} | "
            f"New SL: {pos['sl']} | New TP: {pos['tp']}"
        )
        return True

    def close_order(self, signal: ParsedSignal) -> bool:
        pos = self.simulated_positions.get(signal.symbol)
        if not pos:
            logger.warning(f"⚠️ [DRY-RUN] No open position found for {signal.symbol} to close.")
            return False

        close_price = signal.close_price or pos["entry"]
        logger.info(
            f"🏁 [DRY-RUN] CLOSED #{pos['ticket']} {signal.symbol} at {close_price} | "
            f"Lot: {pos['lot']}"
        )
        del self.simulated_positions[signal.symbol]
        return True


class MT5Trader(BaseTrader):
    """
    Live MetaTrader 5 execution bridge (for Windows VPS).
    """
    def __init__(self):
        try:
            import MetaTrader5 as mt5
            self.mt5 = mt5
        except ImportError:
            raise ImportError(
                "MetaTrader5 package is not installed. Note that MetaTrader5 is only supported on Windows. "
                "Set DRY_RUN=True in .env to run in simulation mode."
            )

        if not self.mt5.initialize(
            path=config.MT5_PATH or None,
            login=config.MT5_LOGIN or None,
            password=config.MT5_PASSWORD or None,
            server=config.MT5_SERVER or None
        ):
            error = self.mt5.last_error()
            raise RuntimeError(f"Failed to initialize MT5: {error}")
        
        account_info = self.mt5.account_info()
        logger.info(
            f"🔗 Connected to MT5 Account: {account_info.login} on {account_info.server} | "
            f"Balance: {account_info.balance} {account_info.currency}"
        )

    def _resolve_symbol(self, raw_symbol: str) -> str:
        mapped = config.BROKER_SYMBOL_MAP.get(raw_symbol, raw_symbol)
        # Select symbol in Market Watch if not already selected
        self.mt5.symbol_select(mapped, True)
        return mapped

    def get_account_balance(self) -> float:
        info = self.mt5.account_info()
        return info.balance if info else 0.0

    def open_order(self, signal: ParsedSignal, lot_size: float) -> Optional[int]:
        symbol = self._resolve_symbol(signal.symbol)
        tick = self.mt5.symbol_info_tick(symbol)
        if not tick:
            logger.error(f"❌ Failed to fetch price tick for {symbol}")
            return None

        is_buy = signal.order_type == "BUY"
        price = tick.ask if is_buy else tick.bid
        order_type = self.mt5.ORDER_TYPE_BUY if is_buy else self.mt5.ORDER_TYPE_SELL

        sl = signal.execution_sl or 0.0
        tp = signal.execution_tp or 0.0

        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot_size,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 998877,
            "comment": "Fx_Ai_Signals",
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_IOC,
        }

        result = self.mt5.order_send(request)
        if result.retcode != self.mt5.TRADE_RETCODE_DONE:
            logger.error(f"❌ Order failed: retcode={result.retcode}, comment={result.comment}")
            return None

        logger.info(f"✅ Live Order placed! Ticket: {result.order} | {symbol} {signal.order_type} {lot_size}")
        return result.order

    def modify_order(self, signal: ParsedSignal) -> bool:
        symbol = self._resolve_symbol(signal.symbol)
        positions = self.mt5.positions_get(symbol=symbol)
        if not positions:
            logger.warning(f"⚠️ No active positions for {symbol} found to modify.")
            return False

        for pos in positions:
            is_buy = pos.type == self.mt5.ORDER_TYPE_BUY
            new_sl = pos.sl
            new_tp = pos.tp

            if signal.sl_min is not None and signal.sl_max is not None:
                new_sl = min(signal.sl_min, signal.sl_max) if is_buy else max(signal.sl_min, signal.sl_max)
            if signal.tp_min is not None and signal.tp_max is not None:
                new_tp = min(signal.tp_min, signal.tp_max) if is_buy else max(signal.tp_min, signal.tp_max)

            request = {
                "action": self.mt5.TRADE_ACTION_SLTP,
                "position": pos.ticket,
                "symbol": symbol,
                "sl": new_sl,
                "tp": new_tp,
            }
            res = self.mt5.order_send(request)
            if res.retcode == self.mt5.TRADE_RETCODE_DONE:
                logger.info(f"🔄 Modified Ticket #{pos.ticket}: SL={new_sl}, TP={new_tp}")
            else:
                logger.error(f"❌ Failed to modify #{pos.ticket}: {res.comment}")
        return True

    def close_order(self, signal: ParsedSignal) -> bool:
        symbol = self._resolve_symbol(signal.symbol)
        positions = self.mt5.positions_get(symbol=symbol)
        if not positions:
            logger.warning(f"⚠️ No active positions for {symbol} found to close.")
            return False

        for pos in positions:
            is_buy = pos.type == self.mt5.ORDER_TYPE_BUY
            tick = self.mt5.symbol_info_tick(symbol)
            price = tick.bid if is_buy else tick.ask
            close_type = self.mt5.ORDER_TYPE_SELL if is_buy else self.mt5.ORDER_TYPE_BUY

            request = {
                "action": self.mt5.TRADE_ACTION_DEAL,
                "position": pos.ticket,
                "symbol": symbol,
                "volume": pos.volume,
                "type": close_type,
                "price": price,
                "deviation": 20,
                "magic": 998877,
                "comment": "Fx_Ai_Signals Close",
                "type_time": self.mt5.ORDER_TIME_GTC,
                "type_filling": self.mt5.ORDER_FILLING_IOC,
            }
            res = self.mt5.order_send(request)
            if res.retcode == self.mt5.TRADE_RETCODE_DONE:
                logger.info(f"🏁 Closed Position #{pos.ticket} for {symbol} at {price}")
            else:
                logger.error(f"❌ Failed to close #{pos.ticket}: {res.comment}")
        return True


def get_trader() -> BaseTrader:
    """Factory function: Returns MT5Trader if DRY_RUN=False and on Windows, else DryRunTrader."""
    if not config.DRY_RUN:
        try:
            return MT5Trader()
        except Exception as e:
            logger.warning(f"⚠️ Could not start MT5Trader ({e}). Falling back to DryRunTrader.")
    return DryRunTrader()


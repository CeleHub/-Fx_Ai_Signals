import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Tuple


class MessageType(Enum):
    NEW_ORDER = "NEW_ORDER"
    UPDATE_SL_TP = "UPDATE_SL_TP"
    CLOSE_POSITION = "CLOSE_POSITION"
    PROFIT_UPDATE = "PROFIT_UPDATE"
    ECONOMIC_CALENDAR = "ECONOMIC_CALENDAR"
    REPORT = "REPORT"
    IGNORED = "IGNORED"


@dataclass
class ParsedSignal:
    message_type: MessageType
    symbol: Optional[str] = None
    order_type: Optional[str] = None  # "BUY" or "SELL"
    entry_min: Optional[float] = None
    entry_max: Optional[float] = None
    sl_min: Optional[float] = None
    sl_max: Optional[float] = None
    tp_min: Optional[float] = None
    tp_max: Optional[float] = None
    suggested_lot: Optional[float] = None
    risk_reward: Optional[str] = None
    close_price: Optional[float] = None
    clean_news_text: Optional[str] = None
    raw_text: str = ""

    @property
    def entry_price(self) -> Optional[float]:
        """Midpoint of entry zone or single entry price."""
        if self.entry_min is not None and self.entry_max is not None:
            return round((self.entry_min + self.entry_max) / 2, 2)
        return self.entry_min

    @property
    def execution_sl(self) -> Optional[float]:
        """
        Conservative SL calculation:
        For BUY: Lower bound of SL zone (gives maximum breathing room).
        For SELL: Upper bound of SL zone.
        """
        if self.sl_min is None:
            return None
        if self.sl_max is None:
            return self.sl_min
        if self.order_type == "BUY":
            return min(self.sl_min, self.sl_max)
        return max(self.sl_min, self.sl_max)

    @property
    def execution_tp(self) -> Optional[float]:
        """
        Conservative TP calculation (TP1 target):
        For BUY: Lower bound of TP zone (first target hit).
        For SELL: Upper bound of TP zone.
        """
        if self.tp_min is None:
            return None
        if self.tp_max is None:
            return self.tp_min
        if self.order_type == "BUY":
            return min(self.tp_min, self.tp_max)
        return max(self.tp_min, self.tp_max)


def _clean_symbol(raw: str) -> str:
    """Normalize symbol by removing #, @, and extra whitespace."""
    if not raw:
        return ""
    clean = re.sub(r"[#@\s]", "", raw).upper()
    return clean


def _parse_zone(text: str, label_pattern: str) -> Tuple[Optional[float], Optional[float]]:
    """
    Extracts zone min and max from formats like:
    'Entry Zone: 4168.79–4171.33' or 'SL Zone: 4151.96-4154.50'
    Handles en-dash (–), hyphen (-), and em-dash (—).
    """
    pattern = rf"{label_pattern}\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:[–—\-]|to)\s*(\d+(?:\.\d+)?)"
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        v1 = float(match.group(1))
        v2 = float(match.group(2))
        return min(v1, v2), max(v1, v2)
    
    # Fallback to single value: 'SL: 4151.96'
    single_pattern = rf"{label_pattern}\s*[:=]?\s*(\d+(?:\.\d+)?)"
    single_match = re.search(single_pattern, text, re.IGNORECASE)
    if single_match:
        val = float(single_match.group(1))
        return val, val

    return None, None


def clean_economic_calendar(text: str) -> str:
    """
    Strips ads and broker links from the economic calendar message.
    Preserves the calendar header, event list, and event summary count.
    """
    # Split by horizontal rule lines (e.g. ━━━━━━━━━━━━━━━━━━━━━━)
    separator_pattern = r"[━\-]{5,}"
    blocks = re.split(separator_pattern, text)
    
    clean_blocks = []
    for block in blocks:
        block_stripped = block.strip()
        if not block_stripped:
            continue
        
        # Stop collecting when ad content appears
        if any(ad_kw in block_stripped.lower() for ad_kw in [
            "ready for the trading day",
            "eightcap",
            "tradingview",
            "open an",
            "account:",
            "cfds involve",
            "roboforex"
        ]):
            break
        
        clean_blocks.append(block_stripped)
    
    separator = "\n" + "━" * 22 + "\n"
    return separator.join(clean_blocks)


def parse_telegram_message(text: str) -> ParsedSignal:
    """
    Classifies and extracts structured data from a Telegram message.
    """
    if not text:
        return ParsedSignal(message_type=MessageType.IGNORED, raw_text=text or "")
    
    raw = text.strip()
    
    # 1. Economic Calendar
    if "ECONOMIC CALENDAR" in raw.upper():
        clean_news = clean_economic_calendar(raw)
        return ParsedSignal(
            message_type=MessageType.ECONOMIC_CALENDAR,
            clean_news_text=clean_news,
            raw_text=raw
        )
    
    # 2. Position Fully Closed / Closed
    if "POSITION FULLY CLOSED" in raw.upper() or "POSITION CLOSED" in raw.upper():
        symbol_match = re.search(r"Symbol:\s*#?([A-Za-z0-9]+)", raw, re.IGNORECASE)
        symbol = _clean_symbol(symbol_match.group(1)) if symbol_match else "XAUUSD"
        
        price_match = re.search(r"at\s*(\d+(?:\.\d+)?)", raw, re.IGNORECASE)
        close_price = float(price_match.group(1)) if price_match else None
        
        lot_match = re.search(r"Closed Lot:\s*(\d+(?:\.\d+)?)", raw, re.IGNORECASE)
        closed_lot = float(lot_match.group(1)) if lot_match else None

        return ParsedSignal(
            message_type=MessageType.CLOSE_POSITION,
            symbol=symbol,
            close_price=close_price,
            suggested_lot=closed_lot,
            raw_text=raw
        )

    # 3. SL/TP Update
    if "SL/TP UPDATE" in raw.upper():
        symbol_match = re.search(r"Symbol:\s*#?([A-Za-z0-9]+)", raw, re.IGNORECASE)
        symbol = _clean_symbol(symbol_match.group(1)) if symbol_match else "XAUUSD"
        
        sl_min, sl_max = _parse_zone(raw, r"(?:🛡️\s*)?#?SL(?:\s*Zone)?")
        tp_min, tp_max = _parse_zone(raw, r"(?:🎯\s*)?#?TP(?:\s*Zone)?")
        
        return ParsedSignal(
            message_type=MessageType.UPDATE_SL_TP,
            symbol=symbol,
            sl_min=sl_min,
            sl_max=sl_max,
            tp_min=tp_min,
            tp_max=tp_max,
            raw_text=raw
        )

    # 4. New Position Opened
    if "NEW POSITION OPENED" in raw.upper() or ("#BUY" in raw.upper() or "#SELL" in raw.upper()):
        # Determine order type: BUY or SELL
        order_type = None
        if "#BUY" in raw.upper() or " BUY " in f" {raw.upper()} ":
            order_type = "BUY"
        elif "#SELL" in raw.upper() or " SELL " in f" {raw.upper()} ":
            order_type = "SELL"
        
        if order_type:
            # Extract symbol (e.g. #XAUUSD or XAUUSD)
            symbol_match = re.search(r"#(XAUUSD|GOLD|[A-Z]{6})", raw, re.IGNORECASE)
            symbol = _clean_symbol(symbol_match.group(1)) if symbol_match else "XAUUSD"
            
            entry_min, entry_max = _parse_zone(raw, r"(?:📍\s*)?Entry(?:\s*Zone)?")
            sl_min, sl_max = _parse_zone(raw, r"(?:🛡️\s*)?#?SL(?:\s*Zone)?")
            tp_min, tp_max = _parse_zone(raw, r"(?:🎯\s*)?#?TP(?:\s*Zone)?")
            
            lot_match = re.search(r"Lot:\s*(\d+(?:\.\d+)?)", raw, re.IGNORECASE)
            suggested_lot = float(lot_match.group(1)) if lot_match else None
            
            rr_match = re.search(r"R:R\s*=\s*([0-9:.]+)", raw, re.IGNORECASE)
            risk_reward = rr_match.group(1) if rr_match else None

            return ParsedSignal(
                message_type=MessageType.NEW_ORDER,
                symbol=symbol,
                order_type=order_type,
                entry_min=entry_min,
                entry_max=entry_max,
                sl_min=sl_min,
                sl_max=sl_max,
                tp_min=tp_min,
                tp_max=tp_max,
                suggested_lot=suggested_lot,
                risk_reward=risk_reward,
                raw_text=raw
            )

    # 5. Profit Update (informational)
    if "PROFIT UPDATE" in raw.upper():
        symbol_match = re.search(r"Symbol:\s*#?([A-Za-z0-9]+)", raw, re.IGNORECASE)
        symbol = _clean_symbol(symbol_match.group(1)) if symbol_match else "XAUUSD"
        return ParsedSignal(
            message_type=MessageType.PROFIT_UPDATE,
            symbol=symbol,
            raw_text=raw
        )

    # 6. Reports
    if "WEEKLY REPORT" in raw.upper() or "DAILY REPORT" in raw.upper():
        return ParsedSignal(
            message_type=MessageType.REPORT,
            raw_text=raw
        )

    # 7. Default: Ignored (Broker Ads, random chat, promo messages)
    return ParsedSignal(
        message_type=MessageType.IGNORED,
        raw_text=raw
    )


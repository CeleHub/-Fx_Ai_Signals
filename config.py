import os
from dataclasses import dataclass
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass
class Config:
    # --- Telegram Userbot Credentials (from https://my.telegram.org) ---
    TELEGRAM_API_ID: int = int(os.getenv("TELEGRAM_API_ID", "0"))
    TELEGRAM_API_HASH: str = os.getenv("TELEGRAM_API_HASH", "")
    TELEGRAM_SESSION_NAME: str = os.getenv("TELEGRAM_SESSION_NAME", "fx_signals_session")
    
    # Source channel to listen to (channel ID e.g. -1001234567890 or @username)
    SIGNAL_CHANNEL_ID: str = os.getenv("SIGNAL_CHANNEL_ID", "")

    # --- Economic News Forwarding Target ---
    # Path to local shared JSON file for existing bot (Pathway A)
    ECONOMIC_CALENDAR_FILE: str = os.getenv("ECONOMIC_CALENDAR_FILE", "economic_calendar.json")

    # Can send via HTTP using a Telegram Bot Token to a chat/group,
    # or forward directly via Telethon userbot to a username/chat.
    FORWARD_BOT_TOKEN: str = os.getenv("FORWARD_BOT_TOKEN", "")
    FORWARD_CHAT_ID: str = os.getenv("FORWARD_CHAT_ID", "")

    # --- Risk Management & Lot Sizing ---
    # Modes:
    # 1. 'signal_with_cap': Uses the signal's lot size, but clamped between MIN_LOT and MAX_LOT.
    # 2. 'risk_percentage': Calculates lots based on account balance & SL distance (e.g. 1% risk).
    # 3. 'balance_scaled': 0.01 lots for every $500 of balance (or BALANCE_PER_001_LOT).
    # 4. 'fixed': Always uses DEFAULT_FIXED_LOT.
    LOT_MODE: str = os.getenv("LOT_MODE", "signal_with_cap")
    MAX_LOT_CAP: float = float(os.getenv("MAX_LOT_CAP", "0.10"))
    MIN_LOT_CAP: float = float(os.getenv("MIN_LOT_CAP", "0.01"))
    DEFAULT_FIXED_LOT: float = float(os.getenv("DEFAULT_FIXED_LOT", "0.01"))
    RISK_PERCENT: float = float(os.getenv("RISK_PERCENT", "1.0"))  # 1% per trade
    BALANCE_PER_001_LOT: float = float(os.getenv("BALANCE_PER_001_LOT", "500.0"))

    # --- Broker & Execution Settings ---
    # When DRY_RUN is True, orders are simulated in logs without touching MT5.
    DRY_RUN: bool = os.getenv("DRY_RUN", "True").lower() in ("true", "1", "yes")
    
    # Exness Symbol standard is XAUUSD or XAUUSDm (cent/pro accounts)
    BROKER_SYMBOL_MAP: dict = None

    # MT5 connection settings (needed when running on Windows VPS)
    MT5_LOGIN: int = int(os.getenv("MT5_LOGIN", "0"))
    MT5_PASSWORD: str = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER: str = os.getenv("MT5_SERVER", "")
    MT5_PATH: str = os.getenv("MT5_PATH", "")

    def __post_init__(self):
        if self.BROKER_SYMBOL_MAP is None:
            self.BROKER_SYMBOL_MAP = {
                "XAUUSD": os.getenv("BROKER_GOLD_SYMBOL", "XAUUSD"),
                "GOLD": os.getenv("BROKER_GOLD_SYMBOL", "XAUUSD")
            }


config = Config()

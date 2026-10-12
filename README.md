# Fx_Ai_Signals: Telegram XAUUSD Trade Copier & News Forwarder

Automated trade copier that reads `XAUUSD` signals from a Telegram channel, executes orders on MetaTrader 5 (Exness), dynamically manages risk and lot sizing, and forwards clean economic calendar news to your other bot.

---

## 🚀 Features

- **Real-Time Signal Listener**: Uses Telethon (Userbot) to listen to private or public channels without needing channel admin rights.
- **Accurate Signal Parser**:
  - Detects `NEW POSITION OPENED`, `#BUY`, `#SELL`.
  - Parses Entry, SL, and TP **Zones** (conservative SL/TP calculation).
  - Handles `🔄 SL/TP UPDATE` (moving stop loss into profit/breakeven).
  - Handles `🏁 Position fully closed` (closes open MT5 trades).
- **Ad Stripper & Economic News Forwarder**:
  - Automatically removes Eightcap / broker ads and links from daily economic calendar posts.
  - Forwards clean news updates directly to your other bot/chat via the Telegram Bot API or Telethon.
- **Filters Spam & Reports**: Automatically ignores broker promotional ads and weekly report summaries.
- **Smart Lot Sizing & Risk Management**:
  - `signal_with_cap`: Uses signal's suggested lot, clamped by safety bounds (`MIN_LOT_CAP` and `MAX_LOT_CAP`).
  - `risk_percentage`: Calculates dynamic lot based on account equity and Stop Loss distance.
  - `balance_scaled`: e.g. 0.01 lot per $500 balance.
- **Dry-Run Simulation Mode**: Full local simulation support on macOS/Linux without requiring Windows or a live MT5 terminal.

---

## 🛠️ Project Structure

```
Fx_Ai_Signals/
├── config.py             # Environment configuration & risk thresholds
├── parser.py             # Signal classification, zone extraction & ad stripping
├── risk_manager.py       # Position sizing, dynamic formulas & lot capping
├── mt5_trader.py         # MT5 order execution & DryRun simulation engine
├── forwarder.py          # Clean economic news forwarder
├── main.py               # Main Telethon event listener loop
├── .env.example          # Environment variables template
├── requirements.txt      # Python dependencies
└── tests/
    ├── test_suite.py     # Unittest suite for parser & risk manager
    └── test_parser.py    # Pytest suite
```

---

## ⚙️ Quick Start (Mac Development / Testing)

### 1. Set Up Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the Unit Tests
Verify parsing on your sample signals:
```bash
python -m unittest tests/test_suite.py
```

### 3. Run a Simulated Cycle (Dry-Run)
Test the entire trade lifecycle (Open -> Profit Update -> Move SL -> Close -> Economic News):
```bash
python main.py --test-cycle
```

---

## 📡 Live Deployment (Windows VPS)

Since the official `MetaTrader5` Python package requires Windows, deploy to your Windows VPS where your Exness MT5 is installed:

1. Copy this project folder to your Windows VPS.
2. Install Python 3.10+ on the VPS and install dependencies:
   ```cmd
   pip install -r requirements.txt
   pip install MetaTrader5
   ```
3. Copy `.env.example` to `.env` and fill in:
   - `TELEGRAM_API_ID` & `TELEGRAM_API_HASH` (from [my.telegram.org](https://my.telegram.org))
   - `SIGNAL_CHANNEL_ID` (channel ID or username)
   - `FORWARD_BOT_TOKEN` & `FORWARD_CHAT_ID` (to forward economic news to your other bot)
   - `DRY_RUN=False`
4. Run the bot:
   ```cmd
   python main.py
   ```
   On first run, Telegram will prompt you for your phone number and login code in the terminal to generate the session file. Once logged in, it runs 24/5 automatically.


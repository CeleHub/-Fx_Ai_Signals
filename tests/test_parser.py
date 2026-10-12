import pytest
from parser import parse_telegram_message, MessageType


SAMPLE_NEW_POSITION = """NEW POSITION OPENED
🔵 #BUY #XAUUSD
📍 Entry Zone: 4168.79–4171.33
🛡️ #SL Zone: 4151.96–4154.50
🎯 #TP Zone: 4197.70–4200.24
🚀 Lot: 0.05
⚖️ R:R = 1:1.72
🕐 15:55 (GMT+3)"""

SAMPLE_PROFIT_UPDATE = """🔥 PROFIT UPDATE
Symbol: #XAUUSD
Status: +50 Pips profit! ✅"""

SAMPLE_SL_TP_UPDATE = """🔄 SL/TP UPDATE
Symbol: #XAUUSD
🛡️ #SL Zone: 4184.06–4186.60 ↻
🎯 #TP Zone: 4197.70–4200.24"""

SAMPLE_POSITION_CLOSED = """🏁 Position fully closed
Symbol: #XAUUSD
📍 at 4188.92
📦 Closed Lot: 0.05/0.05 (remaining 0.00)
💰 Profit/Loss: 94.30 USD
📏 Profit/Loss (Pips): 188.6
🕐 16:32 (GMT+3)"""

SAMPLE_ECONOMIC_NEWS = """📅  ECONOMIC CALENDAR
Wednesday 7 Oct 2026  (GMT+3)
Currencies: USD,EUR  |  🔴 High
━━━━━━━━━━━━━━━━━━━━━━
🔴  17:30  USD  ÇED Crude Oil Inventories Değişimi
        Fcst: 1.070M  |  Prev: 0.922M

🔴  20:00  USD  10 Year Note Auction
        Prev: 4.834%

━━━━━━━━━━━━━━━━━━━━━━
2 event(s) today

━━━━━━━━━━━━━━━━━━━━━━
☀️ READY FOR THE TRADING DAY?

🔥 TRADE DIRECTLY ON TRADINGVIEW WITH EIGHTCAP!

🛡️ Tier-1 regulated: ASIC, FCA & CySEC

📊 Analyse and execute trades directly from TradingView charts.

✅ 100,000+ community indicators
✅ Hundreds of global CFD markets
✅ TradingView, MT4 and MT5

👉 Open an Eightcap account:
https://join.eightcap.com/visit/?bta=44069&nci=6139

⚠️ CFDs involve a high level of risk."""

SAMPLE_NO_ECONOMIC_NEWS = """📅  ECONOMIC CALENDAR
Monday 12 Oct 2026  (GMT+3)
Currencies: USD,EUR  |  🔴 High
━━━━━━━━━━━━━━━━━━━━━━
No scheduled high-impact events for the selected currencies today.

━━━━━━━━━━━━━━━━━━━━━━
No high-impact events today

━━━━━━━━━━━━━━━━━━━━━━
☀️ READY FOR THE TRADING DAY?

🔥 TRADE DIRECTLY ON TRADINGVIEW WITH EIGHTCAP!

🛡️ Tier-1 regulated: ASIC, FCA & CySEC

📊 Analyse and execute trades directly from TradingView charts.

✅ 100,000+ community indicators
✅ Hundreds of global CFD markets
✅ TradingView, MT4 and MT5

👉 Open an Eightcap account:
https://join.eightcap.com/visit/?bta=44069&nci=6139

⚠️ CFDs involve a high level of risk."""

SAMPLE_WEEKLY_REPORT = """📊 WEEKLY REPORT
==========================
✅ Wins: 15
❌ Losses: 5
🏆 Success: 75.0%
--------------------------
📏 Total Pips: 275.8
💰 Net Profit: 220.69 USD
📈 Account Growth: +1.59%

📈 BREAKDOWN BY SYMBOL
==========================
#XAUUSD
  W/L: 15/5 (75%) | Pips: 275.8 | +220.69 USD

@Fx_Ai_Trader

https://my.roboforex.com/en/?a=oldxq"""

SAMPLE_PURE_AD = """🔥 TRADE DIRECTLY ON TRADINGVIEW WITH EIGHTCAP!
👉 Open an Eightcap account: https://join.eightcap.com"""


def test_parse_new_position():
    parsed = parse_telegram_message(SAMPLE_NEW_POSITION)
    assert parsed.message_type == MessageType.NEW_ORDER
    assert parsed.order_type == "BUY"
    assert parsed.symbol == "XAUUSD"
    assert parsed.entry_min == 4168.79
    assert parsed.entry_max == 4171.33
    assert parsed.sl_min == 4151.96
    assert parsed.sl_max == 4154.50
    assert parsed.tp_min == 4197.70
    assert parsed.tp_max == 4200.24
    assert parsed.suggested_lot == 0.05
    assert parsed.risk_reward == "1:1.72"
    # Execution values
    assert parsed.execution_sl == 4151.96  # Conservative bottom for BUY
    assert parsed.execution_tp == 4197.70  # Conservative lower bound for BUY


def test_parse_profit_update():
    parsed = parse_telegram_message(SAMPLE_PROFIT_UPDATE)
    assert parsed.message_type == MessageType.PROFIT_UPDATE
    assert parsed.symbol == "XAUUSD"


def test_parse_sl_tp_update():
    parsed = parse_telegram_message(SAMPLE_SL_TP_UPDATE)
    assert parsed.message_type == MessageType.UPDATE_SL_TP
    assert parsed.symbol == "XAUUSD"
    assert parsed.sl_min == 4184.06
    assert parsed.sl_max == 4186.60
    assert parsed.tp_min == 4197.70
    assert parsed.tp_max == 4200.24


def test_parse_position_closed():
    parsed = parse_telegram_message(SAMPLE_POSITION_CLOSED)
    assert parsed.message_type == MessageType.CLOSE_POSITION
    assert parsed.symbol == "XAUUSD"
    assert parsed.close_price == 4188.92
    assert parsed.suggested_lot == 0.05


def test_parse_economic_calendar_with_news():
    parsed = parse_telegram_message(SAMPLE_ECONOMIC_NEWS)
    assert parsed.message_type == MessageType.ECONOMIC_CALENDAR
    assert parsed.clean_news_text is not None
    assert "Crude Oil Inventories" in parsed.clean_news_text
    assert "10 Year Note Auction" in parsed.clean_news_text
    assert "2 event(s) today" in parsed.clean_news_text
    # Ad and link elements MUST be stripped
    assert "Eightcap" not in parsed.clean_news_text
    assert "TradingView" not in parsed.clean_news_text
    assert "READY FOR THE TRADING DAY" not in parsed.clean_news_text
    assert "CFDs involve" not in parsed.clean_news_text


def test_parse_economic_calendar_no_news():
    parsed = parse_telegram_message(SAMPLE_NO_ECONOMIC_NEWS)
    assert parsed.message_type == MessageType.ECONOMIC_CALENDAR
    assert parsed.clean_news_text is not None
    assert "No high-impact events today" in parsed.clean_news_text
    assert "Eightcap" not in parsed.clean_news_text


def test_parse_report_and_pure_ad():
    parsed_report = parse_telegram_message(SAMPLE_WEEKLY_REPORT)
    assert parsed_report.message_type == MessageType.REPORT

    parsed_ad = parse_telegram_message(SAMPLE_PURE_AD)
    assert parsed_ad.message_type == MessageType.IGNORED


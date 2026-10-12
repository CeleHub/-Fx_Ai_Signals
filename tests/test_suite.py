import unittest
from parser import parse_telegram_message, MessageType
from risk_manager import RiskManager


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


class TestSignalParser(unittest.TestCase):
    def test_parse_new_position(self):
        parsed = parse_telegram_message(SAMPLE_NEW_POSITION)
        self.assertEqual(parsed.message_type, MessageType.NEW_ORDER)
        self.assertEqual(parsed.order_type, "BUY")
        self.assertEqual(parsed.symbol, "XAUUSD")
        self.assertEqual(parsed.entry_min, 4168.79)
        self.assertEqual(parsed.entry_max, 4171.33)
        self.assertEqual(parsed.sl_min, 4151.96)
        self.assertEqual(parsed.sl_max, 4154.50)
        self.assertEqual(parsed.tp_min, 4197.70)
        self.assertEqual(parsed.tp_max, 4200.24)
        self.assertEqual(parsed.suggested_lot, 0.05)
        self.assertEqual(parsed.risk_reward, "1:1.72")
        self.assertEqual(parsed.execution_sl, 4151.96)
        self.assertEqual(parsed.execution_tp, 4197.70)

    def test_parse_profit_update(self):
        parsed = parse_telegram_message(SAMPLE_PROFIT_UPDATE)
        self.assertEqual(parsed.message_type, MessageType.PROFIT_UPDATE)
        self.assertEqual(parsed.symbol, "XAUUSD")

    def test_parse_sl_tp_update(self):
        parsed = parse_telegram_message(SAMPLE_SL_TP_UPDATE)
        self.assertEqual(parsed.message_type, MessageType.UPDATE_SL_TP)
        self.assertEqual(parsed.symbol, "XAUUSD")
        self.assertEqual(parsed.sl_min, 4184.06)
        self.assertEqual(parsed.sl_max, 4186.60)
        self.assertEqual(parsed.tp_min, 4197.70)
        self.assertEqual(parsed.tp_max, 4200.24)

    def test_parse_position_closed(self):
        parsed = parse_telegram_message(SAMPLE_POSITION_CLOSED)
        self.assertEqual(parsed.message_type, MessageType.CLOSE_POSITION)
        self.assertEqual(parsed.symbol, "XAUUSD")
        self.assertEqual(parsed.close_price, 4188.92)
        self.assertEqual(parsed.suggested_lot, 0.05)

    def test_parse_economic_calendar_with_news(self):
        parsed = parse_telegram_message(SAMPLE_ECONOMIC_NEWS)
        self.assertEqual(parsed.message_type, MessageType.ECONOMIC_CALENDAR)
        self.assertIsNotNone(parsed.clean_news_text)
        self.assertIn("Crude Oil Inventories", parsed.clean_news_text)
        self.assertIn("10 Year Note Auction", parsed.clean_news_text)
        self.assertIn("2 event(s) today", parsed.clean_news_text)
        # Ad elements MUST be stripped
        self.assertNotIn("Eightcap", parsed.clean_news_text)
        self.assertNotIn("TradingView", parsed.clean_news_text)
        self.assertNotIn("READY FOR THE TRADING DAY", parsed.clean_news_text)

    def test_parse_economic_calendar_no_news(self):
        parsed = parse_telegram_message(SAMPLE_NO_ECONOMIC_NEWS)
        self.assertEqual(parsed.message_type, MessageType.ECONOMIC_CALENDAR)
        self.assertIsNotNone(parsed.clean_news_text)
        self.assertIn("No high-impact events today", parsed.clean_news_text)
        self.assertNotIn("Eightcap", parsed.clean_news_text)

    def test_parse_report_and_pure_ad(self):
        parsed_report = parse_telegram_message(SAMPLE_WEEKLY_REPORT)
        self.assertEqual(parsed_report.message_type, MessageType.REPORT)

        parsed_ad = parse_telegram_message(SAMPLE_PURE_AD)
        self.assertEqual(parsed_ad.message_type, MessageType.IGNORED)

    def test_risk_manager_clamping(self):
        rm = RiskManager(min_lot_cap=0.01, max_lot_cap=0.10)
        # Test capping
        self.assertEqual(rm.clamp_lot(0.50), 0.10)
        self.assertEqual(rm.clamp_lot(0.005), 0.01)
        self.assertEqual(rm.clamp_lot(0.05), 0.05)

    def test_risk_manager_balance_scaled(self):
        rm = RiskManager(mode="balance_scaled", balance_per_001_lot=500.0, max_lot_cap=0.50)
        self.assertEqual(rm.calculate_lot(account_balance=1000.0), 0.02)
        self.assertEqual(rm.calculate_lot(account_balance=2500.0), 0.05)


if __name__ == "__main__":
    unittest.main()


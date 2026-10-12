import asyncio
import logging
import sys
from config import config
from parser import parse_telegram_message, MessageType
from risk_manager import RiskManager
from mt5_trader import get_trader
from forwarder import forward_economic_news

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("MainSignalCopier")

risk_manager = RiskManager()
trader = get_trader()


async def process_message(text: str, client=None):
    """Processes a raw Telegram message text through parser and execution engine."""
    parsed = parse_telegram_message(text)
    
    if parsed.message_type == MessageType.NEW_ORDER:
        logger.info(f"🚨 [NEW ORDER DETECTED] {parsed.order_type} on {parsed.symbol}")
        # Calculate safe lot size
        lot = risk_manager.calculate_lot(
            suggested_lot=parsed.suggested_lot,
            entry_price=parsed.entry_price,
            stop_loss=parsed.execution_sl
        )
        logger.info(f"📊 Calculated Execution Lot: {lot} (Suggested in signal: {parsed.suggested_lot})")
        trader.open_order(parsed, lot_size=lot)

    elif parsed.message_type == MessageType.UPDATE_SL_TP:
        logger.info(f"🔄 [SL/TP UPDATE DETECTED] for {parsed.symbol}")
        trader.modify_order(parsed)

    elif parsed.message_type == MessageType.CLOSE_POSITION:
        logger.info(f"🏁 [CLOSE POSITION DETECTED] for {parsed.symbol}")
        trader.close_order(parsed)

    elif parsed.message_type == MessageType.ECONOMIC_CALENDAR:
        logger.info("📅 [ECONOMIC CALENDAR DETECTED] Stripping ads and forwarding to other bot...")
        await forward_economic_news(parsed.clean_news_text, telethon_client=client)

    elif parsed.message_type == MessageType.PROFIT_UPDATE:
        logger.info(f"🔥 [PROFIT UPDATE] {parsed.symbol} (Logged)")

    elif parsed.message_type == MessageType.REPORT:
        logger.info("📊 [PERFORMANCE REPORT] Received (Ignored for trading)")

    elif parsed.message_type == MessageType.IGNORED:
        logger.debug("⏭️ Message ignored (Ad or irrelevant content)")


async def main():
    if not config.TELEGRAM_API_ID or not config.TELEGRAM_API_HASH:
        logger.error(
            "❌ Telegram API credentials missing! Please configure TELEGRAM_API_ID and "
            "TELEGRAM_API_HASH in your .env file."
        )
        return

    from telethon import TelegramClient, events

    logger.info("🚀 Starting Fx_Ai_Signals Telegram Copier...")
    logger.info(f"⚙️ Config: DRY_RUN={config.DRY_RUN} | LOT_MODE={config.LOT_MODE} | MAX_LOT={config.MAX_LOT_CAP}")

    client = TelegramClient(config.TELEGRAM_SESSION_NAME, config.TELEGRAM_API_ID, config.TELEGRAM_API_HASH)
    await client.start()
    logger.info("✅ Logged into Telegram successfully!")

    # Resolve target channel
    channel_target = config.SIGNAL_CHANNEL_ID
    if channel_target.startswith("-") or channel_target.isdigit():
        channel_target = int(channel_target)

    logger.info(f"👀 Listening for incoming signals in: {channel_target}")

    @client.on(events.NewMessage(chats=channel_target))
    async def handler(event):
        if event.message and event.message.text:
            logger.info("📩 New message received from channel:")
            logger.debug(event.message.text)
            await process_message(event.message.text, client=client)

    # Keep listening until disconnected
    await client.run_until_disconnected()


if __name__ == "__main__":
    # If run with a sample flag, simulate a complete cycle
    if "--test-cycle" in sys.argv:
        from tests.test_suite import (
            SAMPLE_NEW_POSITION,
            SAMPLE_PROFIT_UPDATE,
            SAMPLE_SL_TP_UPDATE,
            SAMPLE_POSITION_CLOSED,
            SAMPLE_ECONOMIC_NEWS,
        )

        async def run_simulation():
            print("\n========== SIMULATING SIGNAL LIFECYCLE ==========")
            print("\n1. Step 1: New Position Signal")
            await process_message(SAMPLE_NEW_POSITION)
            
            print("\n2. Step 2: Profit Update")
            await process_message(SAMPLE_PROFIT_UPDATE)

            print("\n3. Step 3: SL/TP Update (Moving SL in profit)")
            await process_message(SAMPLE_SL_TP_UPDATE)

            print("\n4. Step 4: Position Closed")
            await process_message(SAMPLE_POSITION_CLOSED)

            print("\n5. Step 5: Economic News Received")
            await process_message(SAMPLE_ECONOMIC_NEWS)
            print("=================================================\n")

        asyncio.run(run_simulation())
    else:
        asyncio.run(main())


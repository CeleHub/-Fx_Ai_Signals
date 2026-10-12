import asyncio
import logging
import sys
from config import config
from parser import parse_telegram_message, MessageType

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ChannelReplay")


async def replay_channel_history(limit: int = 15):
    """
    Connects to Telegram, fetches the last `limit` messages from the target channel,
    and runs them through the parser to verify live compatibility.
    """
    if not config.TELEGRAM_API_ID or not config.TELEGRAM_API_HASH:
        logger.error("❌ Telegram credentials missing in .env")
        return

    from telethon import TelegramClient

    channel_target = config.SIGNAL_CHANNEL_ID
    if not channel_target:
        logger.error("❌ SIGNAL_CHANNEL_ID is not configured in .env")
        return

    if channel_target.startswith("-") or channel_target.isdigit():
        channel_target = int(channel_target)

    client = TelegramClient(config.TELEGRAM_SESSION_NAME, config.TELEGRAM_API_ID, config.TELEGRAM_API_HASH)
    await client.start()
    logger.info(f"✅ Logged in. Fetching last {limit} messages from: {channel_target}...")

    count = 0
    async for message in client.iter_messages(channel_target, limit=limit):
        if not message.text:
            continue
        
        count += 1
        print(f"\n{'='*20} MESSAGE #{count} (ID: {message.id}) {'='*20}")
        parsed = parse_telegram_message(message.text)
        print(f"Type Detected: {parsed.message_type.value}")
        
        if parsed.message_type == MessageType.NEW_ORDER:
            print(f"👉 Order: {parsed.order_type} {parsed.symbol}")
            print(f"👉 Entry Zone: {parsed.entry_min} - {parsed.entry_max} (Exec: {parsed.entry_price})")
            print(f"👉 SL Zone: {parsed.sl_min} - {parsed.sl_max} (Exec SL: {parsed.execution_sl})")
            print(f"👉 TP Zone: {parsed.tp_min} - {parsed.tp_max} (Exec TP: {parsed.execution_tp})")
            print(f"👉 Suggested Lot: {parsed.suggested_lot}")
        elif parsed.message_type == MessageType.UPDATE_SL_TP:
            print(f"👉 SL/TP Update: SL={parsed.sl_min}-{parsed.sl_max} | TP={parsed.tp_min}-{parsed.tp_max}")
        elif parsed.message_type == MessageType.CLOSE_POSITION:
            print(f"👉 Closed: at {parsed.close_price} | Closed Lot: {parsed.suggested_lot}")
        elif parsed.message_type == MessageType.ECONOMIC_CALENDAR:
            print(f"👉 Clean News:\n{parsed.clean_news_text[:150]}...")
        elif parsed.message_type == MessageType.REPORT:
            print("👉 Performance Report (Skipped)")
        elif parsed.message_type == MessageType.IGNORED:
            print("👉 Ad / Promo (Ignored)")

    print(f"\n✅ Finished processing {count} messages from channel history.\n")
    await client.disconnect()


if __name__ == "__main__":
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    asyncio.run(replay_channel_history(limit))


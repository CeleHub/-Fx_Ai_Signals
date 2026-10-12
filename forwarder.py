import logging
from typing import Optional
from config import config

logger = logging.getLogger("NewsForwarder")


async def forward_economic_news(clean_news_text: str, telethon_client=None) -> bool:
    """
    Forwards cleaned economic calendar news to the user's other bot or alert chat.
    Supports:
    1. Telegram Bot API (HTTP webhook) using FORWARD_BOT_TOKEN and FORWARD_CHAT_ID.
    2. Telethon userbot direct message to a bot username or chat ID.
    """
    if not clean_news_text:
        return False

    success = False

    # Method 1: Using Telegram Bot API HTTP POST
    if config.FORWARD_BOT_TOKEN and config.FORWARD_CHAT_ID:
        try:
            import urllib.request
            import json

            url = f"https://api.telegram.org/bot{config.FORWARD_BOT_TOKEN}/sendMessage"
            payload = json.dumps({
                "chat_id": config.FORWARD_CHAT_ID,
                "text": clean_news_text,
                "disable_web_page_preview": True,
            }).encode("utf-8")

            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    logger.info("📰 Economic news forwarded successfully via Telegram Bot API.")
                    success = True
        except Exception as e:
            logger.error(f"❌ Failed to forward news via Telegram Bot API: {e}")

    # Method 2: Fallback via Telethon Userbot if client is provided and chat target is set
    if not success and telethon_client and config.FORWARD_CHAT_ID:
        try:
            target = config.FORWARD_CHAT_ID
            # If target is numeric ID, convert to int
            if target.startswith("-") or target.isdigit():
                target = int(target)
            await telethon_client.send_message(target, clean_news_text)
            logger.info("📰 Economic news forwarded successfully via Telethon Userbot.")
            success = True
        except Exception as e:
            logger.error(f"❌ Failed to forward news via Telethon Userbot: {e}")

    if not success:
        logger.warning(
            "⚠️ Economic news was parsed, but FORWARD_BOT_TOKEN / FORWARD_CHAT_ID is not configured in .env."
        )

    return success


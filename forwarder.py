import logging
from typing import Optional
from config import config

logger = logging.getLogger("NewsForwarder")


async def forward_economic_news(clean_news_text: str, telethon_client=None) -> bool:
    """
    Forwards cleaned economic calendar news:
    1. Pathway A: Saves structured JSON to local disk for the other bot on the VPS.
    2. Pathway B/C: Optionally forwards to a Telegram bot/chat if configured.
    """
    if not clean_news_text:
        return False

    import json
    import datetime

    # 1. Local Shared File Export (Pathway A)
    try:
        has_high_impact = "🔴" in clean_news_text and "No high-impact" not in clean_news_text
        payload = {
            "updated_at": datetime.datetime.now().isoformat(),
            "has_high_impact": has_high_impact,
            "clean_text": clean_news_text
        }
        with open(config.ECONOMIC_CALENDAR_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        logger.info(f"💾 Saved economic calendar to local file: {config.ECONOMIC_CALENDAR_FILE}")
    except Exception as e:
        logger.error(f"❌ Failed to write economic calendar file: {e}")

    success = True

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
            error_details = str(e)
            if hasattr(e, "read"):
                try:
                    error_details += f" -> {e.read().decode('utf-8')}"
                except Exception:
                    pass
            logger.error(f"❌ Failed to forward news via Telegram Bot API: {error_details}")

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


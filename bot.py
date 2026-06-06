"""
ربات تلگرام خبری - خودکار
fixes:
  - حذف کامل همه ایموجی‌ها و استیکرها از متن
  - ارسال صحیح عکس به صورت تصویر (نه فایل)
"""

import asyncio
import logging
import re
import io
import os
import tempfile
from telethon import TelegramClient, events
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
from telethon.tl.types import DocumentAttributeSticker, DocumentAttributeAnimated
from config import (
    API_ID, API_HASH, BOT_TOKEN,
    SOURCE_CHANNELS, TARGET_CHANNEL,
    SESSION_NAME
)

# ─────────────────────────────────────────────
# تنظیم لاگ
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# پاک کردن ایموجی - پوشش کامل یونیکد
# ─────────────────────────────────────────────

EMOJI_PATTERN = re.compile(
    "["
    # ایموجی‌های اصلی
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FA6F"
    "\U0001FA70-\U0001FAFF"
    # سمبل‌ها و علائم
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "\U00002B00-\U00002BFF"
    "\U00002300-\U000023FF"
    "\U00002100-\U0000214F"
    "\U00002190-\U000021FF"
    # اشکال هندسی
    "\U000025A0-\U000025FF"
    # ستاره و نشانه‌ها
    "\U00002B50-\U00002B55"
    "\U00002934-\U00002935"
    "\U000025AA-\U000025AB"
    "\U000025B6"
    "\U000025C0"
    "\U000025FB-\U000025FE"
    # کاراکترهای ترکیبی
    "\U0000200D"
    "\U0000FE0F"
    "\U0000FE00-\U0000FE0F"
    "\U000020D0-\U000020FF"
    "\U0001F004"
    "\U0001F0CF"
    "\U0000203C"
    "\U00002049"
    "\U00000023"
    "\U00000035\U0000FE0F\U000020E3"
    # Variation selectors
    "\U0000FE00-\U0000FE0F"
    # دیگر نمادها
    "\U00002500-\U00002BEF"
    "\U00010000-\U0010FFFF"
    # بولت و نقطه‌ها
    "\u2022"
    "\u2023"
    "\u25E6"
    "\u2043"
    "\u2219"
    "]+",
    flags=re.UNICODE
)

# کاراکترهای خاص تکی که regex بالا نمی‌گیره
EXTRA_SYMBOLS = re.compile(
    r'[\u2022\u2023\u25E6\u2043\u2219\u25AA\u25AB\u25B6\u25C0\u25FB\u25FC\u25FD\u25FE'
    r'\u2600\u2601\u2602\u2603\u2604\u260E\u2611\u2614\u2615\u2618\u261D\u2620\u2622'
    r'\u2623\u2626\u262A\u262E\u262F\u2638\u2639\u263A\u2640\u2642\u2648-\u2653'
    r'\u265F\u2660\u2663\u2665\u2666\u2668\u267B\u267E\u267F\u2692-\u2697\u2699'
    r'\u269B\u269C\u26A0\u26A1\u26A7\u26AA\u26AB\u26B0\u26B1\u26BD\u26BE\u26C4'
    r'\u26C5\u26CE\u26CF\u26D1\u26D3\u26D4\u26E9\u26EA\u26F0-\u26F5\u26F7-\u26FA'
    r'\u26FD\u2702\u2705\u2708-\u270D\u270F\u2712\u2714\u2716\u271D\u2721\u2728'
    r'\u2733\u2734\u2744\u2747\u274C\u274E\u2753-\u2755\u2757\u2763\u2764\u2795'
    r'-\u2797\u27A1\u27B0\u27BF\u2934\u2935\u2B05-\u2B07\u2B1B\u2B1C\u2B50\u2B55'
    r'\u3030\u303D\u3297\u3299]',
    flags=re.UNICODE
)

CHANNEL_TAG_PATTERN = re.compile(r'@[\w]+', re.UNICODE)
TLINK_PATTERN = re.compile(r'https?://t\.me/\S+', re.IGNORECASE)
STAR_PATTERN = re.compile(r'\*+')

def remove_all_emojis(text: str) -> str:
    """حذف کامل همه ایموجی‌ها"""
    text = EMOJI_PATTERN.sub('', text)
    text = EXTRA_SYMBOLS.sub('', text)
    return text


def escape_html(text: str) -> str:
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    return text


def format_news(original_text: str):
    text = original_text

    # حذف همه ایموجی‌ها
    text = remove_all_emojis(text)

    # حذف تگ کانال‌ها
    text = CHANNEL_TAG_PATTERN.sub('', text)

    # حذف لینک‌های t.me
    text = TLINK_PATTERN.sub('', text)

    #حذف*
    text = STAR_PATTERN.sub('',text)

    # پاک‌سازی فاصله‌های اضافی
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = '\n'.join(line.strip() for line in text.split('\n')).strip()

    if not text:
        return None

    text_escaped = escape_html(text)
    return f"🔴 <b>{text_escaped}</b>\n\n<blockquote>@IRANNHAVASHI</blockquote>"


def is_sticker(message) -> bool:
    """تشخیص اینکه پیام استیکر هست یا نه"""
    if not isinstance(message.media, MessageMediaDocument):
        return False
    doc = message.media.document
    if not doc or not doc.attributes:
        return False
    for attr in doc.attributes:
        if isinstance(attr, (DocumentAttributeSticker, DocumentAttributeAnimated)):
            return True
    # بررسی mime type
    if hasattr(doc, 'mime_type') and doc.mime_type in ('image/webp', 'application/x-tgsticker'):
        return True
    return False


# ─────────────────────────────────────────────
# کلاینت‌های تلگرام
# ─────────────────────────────────────────────

user_client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
bot_client = TelegramClient('bot_session', API_ID, API_HASH)


async def send_text_message(text: str):
    try:
        await bot_client.send_message(
            TARGET_CHANNEL,
            text,
            parse_mode='html',
            link_preview=False
        )
        logger.info("✅ پیام متنی ارسال شد.")
    except Exception as e:
        logger.error(f"❌ خطا در ارسال متن: {e}")


async def send_photo_message(message, caption: str):
    """دانلود و ارسال عکس به صورت صحیح با پسوند .jpg"""
    try:
        # دانلود عکس به فایل موقت با پسوند صحیح
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            tmp_path = tmp.name

        await message.download_media(tmp_path)

        # ارسال به عنوان عکس (force_document=False یعنی به صورت تصویر)
        await bot_client.send_file(
            TARGET_CHANNEL,
            tmp_path,
            caption=caption,
            parse_mode='html',
            force_document=False   # ← این مهمه: به صورت عکس ارسال می‌شه نه فایل
        )
        logger.info("✅ عکس ارسال شد.")

    except Exception as e:
        logger.error(f"❌ خطا در ارسال عکس: {e}")
        # اگه عکس نشد، متن رو بفرست
        await send_text_message(caption)
    finally:
        # پاک کردن فایل موقت
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except:
            pass


# ─────────────────────────────────────────────
# هندلر پیام جدید
# ─────────────────────────────────────────────

@user_client.on(events.NewMessage(chats=SOURCE_CHANNELS))
async def handle_new_message(event):
    message = event.message

    # استیکر رو کامل نادیده بگیر
    if is_sticker(message):
        logger.info("⏭ استیکر - رد شد.")
        return

    raw_text = message.text or message.caption or ""

    logger.info(f"📩 پیام از {event.chat_id}: {raw_text[:60]}...")

    if not raw_text.strip():
        logger.info("⏭ بدون متن - رد شد.")
        return

    formatted_text = format_news(raw_text)
    if not formatted_text:
        logger.info("⏭ متن خالی بعد از پردازش - رد شد.")
        return

    has_photo = isinstance(message.media, MessageMediaPhoto)

    if has_photo:
        await send_photo_message(message, formatted_text)
    else:
        await send_text_message(formatted_text)


# ─────────────────────────────────────────────
# اجرای اصلی
# ─────────────────────────────────────────────

async def main():
    logger.info("🚀 ربات در حال راه‌اندازی...")

    await bot_client.start(bot_token=BOT_TOKEN)
    logger.info("✅ کلاینت ربات متصل شد.")

    await user_client.start()
    logger.info("✅ کلاینت یوزر متصل شد.")

    logger.info(f"📡 کانال‌های منبع: {SOURCE_CHANNELS}")
    logger.info(f"📤 کانال هدف: {TARGET_CHANNEL}")
    logger.info("👂 در انتظار اخبار جدید...")

    await user_client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())

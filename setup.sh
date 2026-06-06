#!/bin/bash
# اسکریپت نصب و راه‌اندازی ربات خبری تلگرام

echo "═══════════════════════════════════════"
echo "   ربات خبری تلگرام - راه‌اندازی"
echo "═══════════════════════════════════════"

# بررسی Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 نصب نیست! لطفاً اول نصب کن."
    exit 1
fi

echo "✅ Python3 پیدا شد: $(python3 --version)"

# نصب وابستگی‌ها
echo ""
echo "📦 در حال نصب کتابخانه‌ها..."
pip3 install -r requirements.txt

echo ""
echo "═══════════════════════════════════════"
echo "✅ نصب کامل شد!"
echo ""
echo "📋 قبل از اجرا:"
echo "  1. فایل config.py رو باز کن"
echo "  2. API_ID و API_HASH رو از https://my.telegram.org بگیر"
echo "  3. BOT_TOKEN رو از @BotFather بگیر"
echo "  4. کانال‌های منبع رو در SOURCE_CHANNELS وارد کن"
echo ""
echo "🚀 برای اجرای ربات:"
echo "  python3 bot.py"
echo "═══════════════════════════════════════"

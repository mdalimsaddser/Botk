import re
import asyncio
import httpx
from datetime import datetime
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, CopyTextButton
from telegram.constants import ParseMode

# --- CONFIGURATION ---
API_URL = "http://51.77.216.195/crapi/konek/viewstats"
API_PARAMS = {
    "token": "SlFUNEVBjnd5VodaeHFjhFaAZUJ3U2SHX4-SglOFiFlUjGtlYHI=",
    "records": 5
}
TELEGRAM_BOT_TOKEN = "8953751775:AAHa7s6-Lhbd26D8VfPZyVmt-bLtE2a0igU"
TELEGRAM_CHAT_ID = "8009782290"
BUTTON_URL = "https://t.me/OTP360IIBot?start=ref_8779350358"
FLAG_FILE = "flag.txt"

PROCESSED_KEYS = set()
MSG_COUNT = 0


def load_flags():
    country_map = {}
    try:
        with open(FLAG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and "=" in line:
                    code, value = line.split("=", 1)
                    if "," in value:
                        c_name, c_flag = value.split(",", 1)
                        country_map[code.strip()] = {
                            "name": c_name.strip(),
                            "flag": c_flag.strip()
                        }
                    else:
                        country_map[code.strip()] = {
                            "name": "Unknown",
                            "flag": value.strip()
                        }
    except FileNotFoundError:
        print(f"[!] Warning: {FLAG_FILE} not found.")
    except Exception as e:
        print(f"[!] Error loading flag file: {e}")
    return country_map


def get_country_info(phone_num, country_map):
    phone_str = str(phone_num).lstrip('+')
    for length in [4, 3, 2, 1]:
        prefix = phone_str[:length]
        if prefix in country_map:
            return country_map[prefix]["name"], country_map[prefix]["flag"]
    return "Unknown", "🌐"


def extract_otp(message_text):
    message_text = str(message_text)

    match = re.search(r'\b(\d{6,9})\b', message_text)
    if match:
        return match.group(1)

    match = re.search(r'\b(\d{3,4}[-\s]\d{3,4})\b', message_text)
    if match:
        return match.group(1)

    match = re.search(r'\b(\d{4,5})\b', message_text)
    if match:
        return match.group(1)

    match = re.search(r'\b(\d{3,})\b', message_text)
    if match:
        return match.group(1)

    return "NOT FOUND"


def mask_phone(phone_num):
    phone_str = str(phone_num)
    if len(phone_str) >= 8:
        return phone_str[:4] + "••••" + phone_str[-3:]
    return phone_str


SERVICE_ICONS = {
    "whatsapp":  "🟢 WhatsApp",
    "telegram":  "✈️ Telegram",
    "facebook":  "🔵 Facebook",
    "instagram": "📸 Instagram",
    "twitter":   "🐦 Twitter",
    "tiktok":    "🎵 TikTok",
    "snapchat":  "👻 Snapchat",
    "gmail":     "📧 Gmail",
    "google":    "🔍 Google",
    "apple":     "🍎 Apple",
    "amazon":    "📦 Amazon",
    "microsoft": "🪟 Microsoft",
    "yahoo":     "💜 Yahoo",
    "viber":     "💬 Viber",
    "line":      "💚 Line",
    "wechat":    "💚 WeChat",
    "uber":      "🚗 Uber",
    "lyft":      "🚖 Lyft",
    "paypal":    "💳 PayPal",
    "binance":   "🟡 Binance",
    "coinbase":  "🔵 Coinbase",
    "netflix":   "🎬 Netflix",
    "spotify":   "🎵 Spotify",
    "linkedin":  "💼 LinkedIn",
}


def get_service_label(client_name):
    key = client_name.lower().strip()
    for service, label in SERVICE_ICONS.items():
        if service in key:
            return label
    return f"📱 {client_name}"


def build_message(client_name, masked_phone, otp_code, country_name, country_flag, raw_message):
    global MSG_COUNT
    MSG_COUNT += 1

    country_code = country_name.split("/")[0].strip()[:2].upper()
    service_icon = get_service_label(client_name)

    msg_preview = str(raw_message).strip().replace("\n", " ")
    if len(msg_preview) > 85:
        msg_preview = msg_preview[:82] + "..."

    text = (
        f"<b>⚡ 𝕺𝕿𝕻  𝕬𝖀𝕿𝕺  𝕾𝕹𝕬𝕹𝕹𝕰𝕽 ⚡</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>🌍 ɴᴀᴛɪᴏɴ :</b> {country_flag} <code>{country_code}</code> <i>({country_name})</i>\n"
        f"<b>💼 sᴇʀᴠɪᴄᴇ :</b> {service_icon}\n\n"
        f"📞 <b>ᴛᴀʀɢᴇᴛ ɴᴜᴍʙᴇʀ:</b>\n"
        f" ╚══► <code>{masked_phone}</code>\n\n"
        f"🔑 <b>ᴇxᴛʀᴀᴄᴛᴇᴅ ᴏᴛᴘ ᴄᴏᴅᴇ:</b>\n"
        f" ╚══► 💎 <b><tg-spoiler>{otp_code}</tg-spoiler></b> 💎\n\n"
        f"💬 <b>ʀᴀᴡ ᴍᴇssᴀɢᴇ:</b>\n"
        f"<blockquote>{msg_preview}</blockquote>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"<i>🚀 Stream ID: #{MSG_COUNT:04d}  |  🕒 {datetime.utcnow().strftime('%H:%M:%S')} UTC</i>"
    )
    return text


async def main_loop():
    limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)

    async with httpx.AsyncClient(limits=limits, timeout=5.0) as client:
        bot = Bot(token=TELEGRAM_BOT_TOKEN)
        print("[+] Main.py OTP Monitor Active — Interval: 1s")

        while True:
            country_map = load_flags()

            try:
                response = await client.get(API_URL, params=API_PARAMS)

                if response.status_code == 200:
                    data = response.json()

                    records = []
                    if isinstance(data, list):
                        records = data
                    elif isinstance(data, dict):
                        for key in ['data', 'records', 'results']:
                            if key in data and isinstance(data[key], list):
                                records = data[key]
                                break
                        if not records:
                            records = [data]

                    for record in reversed(records):
                        dt = record.get("dt") or record.get("date")
                        phone_num = record.get("num") or record.get("phone")
                        client_name = record.get("cli") or record.get("service") or "Unknown"
                        raw_message = record.get("message") or record.get("msg") or ""

                        if not dt or not phone_num:
                            continue

                        unique_key = f"{dt}_{phone_num}"

                        if unique_key not in PROCESSED_KEYS:
                            otp_code = extract_otp(raw_message)
                            country_name, country_flag = get_country_info(phone_num, country_map)
                            masked_phone = mask_phone(phone_num)

                            formatted_text = build_message(
                                client_name, masked_phone, otp_code,
                                country_name, country_flag, raw_message
                            )

                            keyboard = InlineKeyboardMarkup([
                                [
                                    InlineKeyboardButton(
                                        f"📋 [ COPY OTP : {otp_code} ]",
                                        copy_text=CopyTextButton(text=otp_code)
                                    )
                                ],
                                [
                                    InlineKeyboardButton("🏆 Get Number", url=BUTTON_URL),
                                    InlineKeyboardButton("🎯 Pro Methods", url=BUTTON_URL)
                                ],
                                [
                                    InlineKeyboardButton("🚀 Join Official Support Hub 🚀", url=BUTTON_URL)
                                ]
                            ])

                            try:
                                await bot.send_message(
                                    chat_id=TELEGRAM_CHAT_ID,
                                    text=formatted_text,
                                    parse_mode=ParseMode.HTML,
                                    reply_markup=keyboard
                                )
                                print(f"[+] Sent Main.py UI -> {unique_key} | OTP: {otp_code}")
                                PROCESSED_KEYS.add(unique_key)
                            except Exception as tx_err:
                                print(f"[!] Telegram Error: {tx_err}")

                if len(PROCESSED_KEYS) > 1000:
                    PROCESSED_KEYS.clear()

            except httpx.HTTPError:
                pass
            except Exception as e:
                print(f"[!] Core Error: {e}")

            await asyncio.sleep(1)


if __name__ == "__main__":
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        print("\n[-] Monitor stopped.")

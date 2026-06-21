import requests
from bs4 import BeautifulSoup
import telebot
import json
import os
import time

# ====================== CONFIG ======================
CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "bot_token": "YOUR_BOT_TOKEN_HERE",
    "chat_id": "YOUR_CHAT_ID_HERE"   # Можно оставить пустым, бот будет отвечать в чат пользователя
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
        print(f"✅ Создан файл {CONFIG_FILE}. Заполни его токеном бота!")
        exit(1)
    
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

config = load_config()
bot = telebot.TeleBot(config["bot_token"])


def parse_player(account_id: str):
    url = f"https://www.clashofstats.com/players/{account_id}/army?lang=en"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'
        
        soup = BeautifulSoup(response.text, 'html.parser')

        data = {
            "th_level": "Не найдено",
            "bh_level": "Не найдено",
            "trophies": "Не найдено",
            "player_level": "Не найдено",
            "king": "Не найдено",
            "queen": "Не найдено",
            "warden": "Не найдено",
            "champion": "Не найдено"
        }

        # Уровень ратуши и Дома Строителя
        for span in soup.find_all('span'):
            text = span.text.strip()
            if text.startswith("TH"):
                data["th_level"] = text
            elif text.startswith("BH"):
                data["bh_level"] = text

        # Трофеи
        for chip in soup.find_all('span', class_='v-chip'):
            if 'trophy' in str(chip):
                trophy_span = chip.find('span', class_='body-2')
                if trophy_span:
                    data["trophies"] = ''.join(filter(str.isdigit, trophy_span.text))
                    break

        # Уровень профиля
        for lvl in soup.find_all('span', class_='v-chip'):
            if 'xp' in str(lvl):
                lvl_span = lvl.find('span', class_='body-2')
                if lvl_span:
                    data["player_level"] = lvl_span.text.strip()
                    break

        # Герои
        heroes = {
            "Barbarian King": "king",
            "Archer Queen": "queen",
            "Grand Warden": "warden",
            "Royal Champion": "champion"
        }

        for hero_name, key in heroes.items():
            a_tag = soup.find('a', {'aria-label': hero_name})
            if a_tag:
                for span in a_tag.find_all('span', recursive=True):
                    if span.string and span.string.isdigit():
                        data[key] = span.string
                        break

        return data

    except Exception as e:
        return {"error": str(e)}


# ====================== БОТ ======================

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "👋 Привет! Отправь мне ID аккаунта Clash of Clans, и я покажу информацию о нём.")


@bot.message_handler(func=lambda m: True)
def handle_account(message):
    account_id = message.text.strip().upper()
    
    bot.send_message(message.chat.id, f"🔍 Парсю аккаунт **{account_id}**...")
    
    data = parse_player(account_id)
    
    if "error" in data:
        bot.send_message(message.chat.id, f"❌ Ошибка при парсинге: {data['error']}")
        return

    text = f"""
📊 **Информация об аккаунте {account_id}**

🏠 Уровень ратуши: **{data['th_level']}**
🏗️ Дом Строителя: **{data['bh_level']}**
🏆 Трофеи: **{data['trophies']}**
⭐ Уровень: **{data['player_level']}**

👑 Герои:
• Король варваров: **{data['king']}**
• Королева лучниц: **{data['queen']}**
• Хранитель: **{data['warden']}**
• Королевский чемпион: **{data['champion']}**
    """.strip()

    bot.send_message(message.chat.id, text)


if __name__ == "__main__":
    print("Clash of Clans Parser запущен...")
    bot.infinity_polling()
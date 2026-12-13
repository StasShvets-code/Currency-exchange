import telebot
import os
import time
import requests
import webbrowser

from dotenv import load_dotenv
from telebot import types

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
bot = telebot.TeleBot(TOKEN)

converter_url = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
CACHE_TTL = 3600

_rates = {}
_rates_time = 0
user_amount = {}

def get_rates():
    global _rates, _rates_time
    if not _rates or time.time() - _rates_time > CACHE_TTL:
        data = requests.get(converter_url, timeout = 10).json()
        _rates = {item['cc']: item["rate"] for item in data}
        _rates["UAH"] = 1.0
        _rates_time = time.time()
    return _rates

def convert(amount, from_cc, to_cc):
    rates = get_rates()
    return amount * rates[from_cc] / rates[to_cc]

@bot.message_handler(commands = ['start'])
def start(message):
    bot.send_message(message.chat.id, 'Введіть суму')
    bot.register_next_step_handler(message, summa)


def summa(message):
    try:
        amount = float(message.text.strip().replace(',', '.'))
    except ValueError:
        bot.send_message(message.chat.id, 'Неправильний формат. Введіть суму')
        bot.register_next_step_handler(message, summa)
        return

    if amount > 0:
        user_amount[message.chat.id] = amount
        markup = types.InlineKeyboardMarkup(row_width = 2)
        btn1 = types.InlineKeyboardButton('UAH/USD', callback_data = 'UAH/USD')
        btn2 = types.InlineKeyboardButton('USD/UAH', callback_data='USD/UAH')
        btn3 = types.InlineKeyboardButton('UAH/EUR', callback_data='UAH/EUR')
        btn4 = types.InlineKeyboardButton('EUR/UAH', callback_data='EUR/UAH')
        btn5 = types.InlineKeyboardButton('USD/EUR', callback_data='USD/EUR')
        btn6 = types.InlineKeyboardButton('EUR/USD', callback_data='EUR/USD')
        btn7 = types.InlineKeyboardButton('Інша валюта', callback_data='else')
        markup.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7)
        bot.send_message(message.chat.id, 'Оберіть пару валют', reply_markup = markup)
    else:
        bot.send_message(message.chat.id, 'Число більше за 0. Введіть суму')
        bot.register_next_step_handler(message, summa)


@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    if chat_id not in user_amount:
        bot.send_message(chat_id, 'Спочатку введіть суму')
        bot.register_next_step_handler(call.message, summa)
        return

    if call.data != 'else':
        from_cc, to_cc = call.data.split('/')
        try:
            res = convert(user_amount[chat_id], from_cc, to_cc)
        except Exception:
            bot.send_message(chat_id, 'Не вдалося отримати курс. Спробуйте пізніше')
            return
        bot.send_message(chat_id, f'{round(res, 2)} {to_cc}')
        msg = bot.send_message(chat_id, 'Введіть нову суму:')
        bot.register_next_step_handler(msg, summa)
    else:
        msg = bot.send_message(chat_id, 'Введіть пару валют через "/", наприклад UAH/PLN')
        bot.register_next_step_handler(msg, my_currency)

def my_currency(message):
    chat_id = message.chat.id
    try:
        from_cc, to_cc = message.text.strip().upper().split('/')
        res = convert(user_amount[chat_id], from_cc, to_cc)
    except Exception:
        bot.send_message(message.chat.id, 'Неправильний формат або невідома валюта. Введіть заново')
        bot.register_next_step_handler(message, my_currency)
        return

    bot.send_message(chat_id, f'{round(res, 2)} {to_cc}')
    msg = bot.send_message(chat_id, 'Введіть нову суму:')
    bot.register_next_step_handler(msg, summa)

@bot.message_handler(commands = ['site'])
def site(message):
    chat_id = message.chat.id
    markup = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton('Відкрити сайт', url = 'https://www.youtube.com/watch?v=dQw4w9WgXcQ')
    markup.add(btn)
    bot.send_message(chat_id, 'Натисніть, щоб відкрити:', reply_markup = markup)

@bot.message_handler(commands = ['stop'])
def stop(message):
    chat_id = message.chat.id
    bot.clear_step_handler_by_chat_id(chat_id)
    user_amount.pop(chat_id, None)
    bot.send_message(chat_id, 'Зупинено. Щоб почати знову, натисніть /start')

bot.polling(none_stop = True)
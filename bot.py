import telebot
import random
import os
import time
import threading

# ────────────────────────────────────────────────
# Твои настройки
TOKEN = '7148576394:AAHZ_FJozjDGIILk88SMKOerHdiyyRemWXs'
CHANNEL_ID = '@Out_Loud_Channel'
ALLOWED_USER_ID = 7656060949          # Только ты

IMAGES_FOLDER = 'images'

INTROS_FILE = 'intros.txt'
QUESTIONS_FILE = 'questions.txt'

SIGNATURE = "\n\n**[Больше вопросов здесь](https://t.me/Out_Loud_Bot)**"
# ────────────────────────────────────────────────

bot = telebot.TeleBot(TOKEN)

# Состояние ожидания ввода
waiting_for = {}  # user_id → 'intros' / 'questions'

def load_list(filename):
    if not os.path.exists(filename):
        with open(filename, 'w', encoding='utf-8') as f:
            pass
        return []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        return [line.strip() for line in lines if line.strip()]
    except Exception as e:
        print(f"Ошибка чтения {filename}: {e}")
        return []

def save_list(data, filename):
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for item in data:
                f.write(item + '\n')
        print(f"Сохранено в {filename}: {len(data)} строк")
    except Exception as e:
        print(f"Ошибка сохранения {filename}: {e}")

introductions = load_list(INTROS_FILE)
questions = load_list(QUESTIONS_FILE)

print(f"Загружено вступлений: {len(introductions)}")
print(f"Загружено вопросов:   {len(questions)}")

def publish_post():
    global introductions, questions

    if len(introductions) == 0 or len(questions) == 0:
        print("Списки пустые — пост не отправлен")
        return

    intro = random.choice(introductions)
    num_questions = random.randint(1, 5)
    selected_questions = random.sample(questions, min(num_questions, len(questions)))

    # Жирное вступление
    intro_bold = f"**{intro}**"

    # Вопросы без изменений
    questions_text = "\n".join(selected_questions)

    # Вся подпись — жирная ссылка целиком
    signature = SIGNATURE

    # Собираем пост
    post_text = f"{intro_bold}\n\n{questions_text}{signature}"

    images = [f for f in os.listdir(IMAGES_FOLDER)
              if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif'))]

    if not images:
        print("Нет картинок в images/")
        return

    random_image = random.choice(images)
    image_path = os.path.join(IMAGES_FOLDER, random_image)

    try:
        with open(image_path, 'rb') as photo:
            bot.send_photo(
                chat_id=CHANNEL_ID,
                photo=photo,
                caption=post_text,
                parse_mode='Markdown'
            )
        print(f"✅ Опубликован пост ({num_questions} вопросов)")
    except Exception as e:
        print(f"Ошибка отправки: {e}")

# ────────────────────────────────────────────────
# Команды админа
# ────────────────────────────────────────────────

@bot.message_handler(commands=['help'])
def help_command(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return

    help_text = (
        "Команды админа:\n\n"
        "• /help — этот список\n"
        "• /add_intro [текст] — добавить одно вступление\n"
        "• /add_question [текст] — добавить один вопрос\n"
        "• /add_intros — начать добавление нескольких вступлений (следующим сообщением)\n"
        "• /add_questions — начать добавление нескольких вопросов (следующим сообщением)\n"
        "• /list_intros — показать все вступления\n"
        "• /list_questions — показать все вопросы\n"
        "• /clear_intros — очистить список вступлений\n"
        "• /clear_questions — очистить список вопросов\n"
        "• /reload — перезагрузить списки из файлов\n"
        "• /post — опубликовать пост в канал вручную\n\n"
        "После /add_intros или /add_questions просто пришли следующее сообщение — все строки станут отдельными пунктами."
    )
    bot.reply_to(message, help_text)

@bot.message_handler(commands=['add_intros'])
def start_add_intros(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    waiting_for[message.from_user.id] = 'intros'
    bot.reply_to(message, "Отправь следующее сообщение — каждую строку я приму как отдельное вступление.\nМожно прислать большой текст с переносами строк.")

@bot.message_handler(commands=['add_questions'])
def start_add_questions(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    waiting_for[message.from_user.id] = 'questions'
    bot.reply_to(message, "Отправь следующее сообщение — каждую строку я приму как отдельный вопрос.\nМожно прислать большой текст с переносами строк.")

@bot.message_handler(commands=['add_intro'])
def add_single_intro(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    text = message.text.replace('/add_intro', '').strip()
    if not text:
        bot.reply_to(message, "Напиши текст после команды")
        return
    introductions.append(text)
    save_list(introductions, INTROS_FILE)
    bot.reply_to(message, f"Добавлено 1 вступление (всего {len(introductions)})")

@bot.message_handler(commands=['add_question'])
def add_single_question(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    text = message.text.replace('/add_question', '').strip()
    if not text:
        bot.reply_to(message, "Напиши текст после команды")
        return
    questions.append(text)
    save_list(questions, QUESTIONS_FILE)
    bot.reply_to(message, f"Добавлен 1 вопрос (всего {len(questions)})")

@bot.message_handler(func=lambda m: True)
def handle_waiting_input(message):
    if message.from_user.id not in waiting_for:
        return

    mode = waiting_for.pop(message.from_user.id)
    text = message.text.strip()

    if not text:
        bot.reply_to(message, "Пустое сообщение — ничего не добавлено.")
        return

    new_items = [line.strip() for line in text.split('\n') if line.strip()]

    if mode == 'intros':
        introductions.extend(new_items)
        save_list(introductions, INTROS_FILE)
        bot.reply_to(message, f"Добавлено {len(new_items)} вступлений\nВсего теперь: {len(introductions)}")
    elif mode == 'questions':
        questions.extend(new_items)
        save_list(questions, QUESTIONS_FILE)
        bot.reply_to(message, f"Добавлено {len(new_items)} вопросов\nВсего теперь: {len(questions)}")

@bot.message_handler(commands=['list_intros'])
def list_intros(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    if not introductions:
        bot.reply_to(message, "Список вступлений пуст")
        return
    text = "Вступления:\n" + "\n".join([f"• {item}" for item in introductions])
    for chunk in [text[i:i+3800] for i in range(0, len(text), 3800)]:
        bot.reply_to(message, chunk)

@bot.message_handler(commands=['list_questions'])
def list_questions(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    if not questions:
        bot.reply_to(message, "Список вопросов пуст")
        return
    text = "Вопросы:\n" + "\n".join([f"• {item}" for item in questions])
    for chunk in [text[i:i+3800] for i in range(0, len(text), 3800)]:
        bot.reply_to(message, chunk)

@bot.message_handler(commands=['clear_intros'])
def clear_intros(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    global introductions
    introductions = []
    save_list(introductions, INTROS_FILE)
    bot.reply_to(message, "Список вступлений очищен")

@bot.message_handler(commands=['clear_questions'])
def clear_questions(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    global questions
    questions = []
    save_list(questions, QUESTIONS_FILE)
    bot.reply_to(message, "Список вопросов очищен")

@bot.message_handler(commands=['reload'])
def reload_lists(message):
    if message.from_user.id != ALLOWED_USER_ID:
        return
    global introductions, questions
    introductions = load_list(INTROS_FILE)
    questions = load_list(QUESTIONS_FILE)
    bot.reply_to(message, f"Перезагружено:\nвступлений: {len(introductions)}\nвопросов: {len(questions)}")

@bot.message_handler(commands=['post'])
def manual_post(message):
    if message.from_user.id != ALLOWED_USER_ID:
        bot.reply_to(message, "Только админ")
        return
    publish_post()
    bot.reply_to(message, "Пост отправлен в канал")

# Запуск
if __name__ == '__main__':
    print("Бот запущен. Автопост раз в 24 ч + админ-команды")
    
    def polling():
        bot.infinity_polling(skip_pending=True, none_stop=True)
    
    threading.Thread(target=polling, daemon=True).start()
    
    while True:
        publish_post()
        time.sleep(9000)  # 24 часа   ← для теста можно 300
import aiosqlite
from datetime import date, timedelta


# WORDS_DB = "english_words.db"
# USERS_DB = "users.db"
# USER_WORDS_DB = "user_words.db"
DB = "bot.db"
#users
#users_words
#words
#daily_progress
DB_STATES = "state.db"

# async def debug_repeat_words(user_id):
#     async with aiosqlite.connect(DB) as db:
#         cursor = await db.execute("""
#             SELECT word_id, correct_count, wrong_count, next_review, know
#             FROM users_words
#             WHERE user_id = ?
#         """, (user_id,))
#
#         rows = await cursor.fetchall()
#
#         print("\n=== WORDS TO REPEAT ===")
#         for row in rows:
#             print(
#                 f"word_id={row[0]}, "
#                 f"correct={row[1]}, "
#                 f"wrong={row[2]}, "
#                 f"next_review={row[3]}, "
#                 f"know={row[4]}"
#             )
#         print("=======================\n")


async def init_users_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        user_id INTEGER UNIQUE,
        full_name TEXT,
        daily_goal INTEGER DEFAULT 5,
        streak INTEGER DEFAULT 0,
        last_streak_date TEXT
        )
        """
                         )
        await db.commit()
async def init_user_words_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users_words(
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    word_id INTEGER,
    know INTEGER DEFAULT 0,
    correct_count INTEGER DEFAULT 0,
    wrong_count INTEGER DEFAULT 0,
    next_review INTEGER DEFAULT 1,
    UNIQUE(user_id, word_id)
)
        """
                         )
        await db.commit()
#таблица ежедневного прогресса
async def init_daily_progress_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS daily_progress(
        id INTEGER PRIMARY KEY,
        user_id INTEGER UNIQUE,
        words_learned INTEGER,
        last_day_learned TEXT 
        )
        """ #last_days_learned не используется
                         )
        await db.commit()
#таблица переменных приложения(дата последнего сброса)
async def init_app_state_db():
    async with aiosqlite.connect(DB_STATES) as db:
        await db.execute("""
           CREATE TABLE IF NOT EXISTS app_state(
           key TEXT PRIMARY KEY,
            value TEXT
           )
           """
                         )
        today = (date.today()- timedelta(days=1)).isoformat()
        await db.execute("""
            INSERT OR IGNORE INTO app_state(key, value)
            VALUES ('last_reset_date', ?)
        """, (today,))#добавление сегодняшней даты
        await db.commit()



async def add_user(user_id, full_name):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
        SELECT 1 FROM users WHERE user_id = ?
        """, (int(user_id), ))
        exists = await cursor.fetchone()
        if exists:
            return False

        await db.execute("""
        INSERT INTO users (user_id, full_name, streak, last_streak_date) VALUES(?, ?, ?, ?)
        """, (user_id, full_name, 1, date.today().isoformat())
                         )
        await db.commit()
        return True
#добавление строки о пользователе в ежедневный прогресс
async def init_user_progress(user_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            INSERT OR IGNORE INTO daily_progress(user_id, words_learned)
            VALUES (?, 0)
        """, (user_id,))
        await db.commit()

async def get_users():
    async with aiosqlite.connect(DB) as db:
            cursor = await db.execute("""
            SELECT user_id, full_name FROM users
            """
                             )
            result = await cursor.fetchall()#получает все записи
            return result

#получение слова по id
async def get_word_by_id(word_id):
    async with aiosqlite.connect(DB) as db:
            cursor = await db.execute("""
            SELECT english, russian FROM words WHERE id = ?
            """, (word_id,))
            result = await cursor.fetchone()
            return result

#берет слово, которое пользователь еще не добавил
async def pull_word(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
            SELECT id, english, russian
            FROM words
            WHERE id NOT IN (
                SELECT word_id
                FROM users_words
                WHERE user_id = ?
            )
            ORDER BY RANDOM()
            LIMIT 1
        """, (user_id,))

        return await cursor.fetchone()

#берет слово которое пользователь должен повторить
async def pull_word_to_repeat(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
                    SELECT w.id, w.english, w.russian
                    FROM words w
                    JOIN users_words uw
                        ON w.id = uw.word_id
                    WHERE uw.user_id = ?
                      AND uw.next_review = 0
                      AND uw.know = 0
                    ORDER BY RANDOM()
                    LIMIT 1
                """, (user_id,))
        return await cursor.fetchone()

#возвращает ВСЕ слова, которые пользователь должен повторить
async def get_all_words_to_repeat(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
                    SELECT w.id, w.english, w.russian, uw.correct_count,
                uw.wrong_count
                    FROM words w
                    JOIN users_words uw
                        ON w.id = uw.word_id
                    WHERE uw.user_id = ?
                      AND uw.next_review = 0
                      AND uw.know = 0
                    ORDER BY RANDOM()
                """, (user_id,))

        words = await cursor.fetchall()

        return words


#возвращает количество слов для повторения
async def get_repeat_words_count(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM users_words
            WHERE user_id = ?
              AND next_review = 0
              AND know = 0
        """, (user_id,))
        return (await cursor.fetchone())[0]

#возвращает количество слов во всей бд
async def get_all_words_count():
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM words
        """)
        return (await cursor.fetchone())[0]

#достает 3 рандомных слова(для неверных вариантов при повторении)
async def pull_random_wrong_words(word_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
            SELECT english
            FROM words
            WHERE id != ?
            ORDER BY RANDOM()
            LIMIT 3
            """, (word_id,))
        return await cursor.fetchall()

#увеличение счетчика неправильного ответа
async def increase_wrong_count(user_id, word_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            UPDATE users_words
            SET wrong_count = wrong_count + 1
            WHERE user_id = ? AND word_id = ?
        """, (user_id, word_id))
        await db.commit()


days_to_repeat = {0:1, 1:2, 2:3, 3:7, 4:14, 5:30}
#увеличение счетчика правильного ответа
async def increase_correct_count(user_id, word_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
                    SELECT correct_count
                    FROM users_words
                    WHERE user_id = ? AND word_id = ?
                """, (user_id, word_id))
        cor_coun = (await cursor.fetchone())[0]
        if cor_coun > 5:
            return False, cor_coun

        next_repeat = days_to_repeat[cor_coun]
        await db.execute("""
            UPDATE users_words
            SET correct_count = correct_count + 1,
            next_review = ?
            WHERE user_id = ? AND word_id = ?
        """, (next_repeat, user_id, word_id))
        await db.commit()
        return True, cor_coun + 1


#добавление слова в список изучаемых
async def add_word_to_users_words(user_id, word_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            INSERT INTO users_words(user_id, word_id)
            VALUES (?, ?)
        """, (user_id, word_id))
        await db.commit()


#при изучении одного нового слова обновление прогресса
async def upgrade_daily_progress(user_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            UPDATE daily_progress
            SET words_learned = words_learned + 1
            WHERE user_id = ?
        """, (user_id,))
        await db.commit()


#проверка достижения ежедневной цели
#Ещё совет: проверь случай, когда запись в daily_progress ещё не существует.
#Тогда fetchone() вернёт None, и код упадёт. Это частая ошибка в таких ботах.
async def check_daily_progress(user_id):
    async with aiosqlite.connect(DB) as db:
        c1 = await db.execute(
            "SELECT daily_goal FROM users WHERE user_id = ?",
            (user_id,)
        )
        daily_goal = (await c1.fetchone())[0]

        c2 = await db.execute(
            "SELECT words_learned FROM daily_progress WHERE user_id = ?",
            (user_id,)
        )
        daily_progress = (await c2.fetchone())[0]

        return daily_progress, daily_goal

#добавляет слово к выученным или обновляет до выученного
async def add_word_to_learned(user_id, word_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
            INSERT INTO users_words(user_id, word_id, know)
            VALUES (?, ?, 1)
            ON CONFLICT(user_id, word_id)
            DO UPDATE SET know = 1
        """, (user_id, word_id))

        await db.commit()

#/////////////////////НАСТРОЙКИ/////////////////
#изменение ежедневной цели
async def change_daily_goal(goal, user_id):
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
               UPDATE users
               SET daily_goal = ?
               WHERE user_id = ?
           """, (goal, user_id,))
        await db.commit()

#/////////////////СТАТИСТИКА///////////////
#возвращает количество знакомых слов и процент правильных ответов
async def get_stats(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM users_words
            WHERE user_id = ? AND know = 1
        """, (user_id,))
        known_words = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT
                COALESCE(SUM(correct_count), 0), 
                COALESCE(SUM(wrong_count), 0)
            FROM users_words
            WHERE user_id = ?
        """, (user_id,))
        cc, wc = await cursor.fetchone()
        total = cc + wc
        acc = cc / total if total > 0 else 0
        return known_words, acc

#обновление стрика при изучении слова
async def update_streak(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
        SELECT streak, last_streak_date FROM users
        WHERE user_id = ?
        """, (user_id,))
        streak, last_streak_date = (await cursor.fetchone())[:2]
        streak = int(streak)

        today = date.today().isoformat()
        print("today:", today)
        print("last_streak_date:", repr(last_streak_date))
        print("yesterday:", (date.today() - timedelta(days=1)).isoformat())
        #если стрик сохранен со вчера
        if (date.today() - timedelta(days=1)).isoformat() == last_streak_date:
            await db.execute("""
            UPDATE users
            SET streak = streak + 1,
            last_streak_date = ?
            WHERE user_id = ?""", (today,user_id,))
            streak = streak + 1
        #если стрик уже обновлен сегодня
        elif last_streak_date == today:
            return streak
        #если стрик прерван
        else:
            await db.execute("""
            UPDATE users
            SET streak = 1,
            last_streak_date = ?
            WHERE user_id = ?""", (today,user_id,))
            streak = 1
        await db.commit()

        return streak

async def get_streak(user_id):
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute("""
        SELECT streak, last_streak_date FROM users WHERE user_id = ?
        """, (user_id,))
        data = (await cursor.fetchone())[:2]
        return data #streak, last_streak_date




#обновление счетчика дневных слов каждый лень
async def refresh_daily_progress():
    async with aiosqlite.connect(DB_STATES) as db:
        cursor = await db.execute("""
        SELECT value FROM app_state WHERE key = 'last_reset_date'
        """)
        data = (await cursor.fetchone())[0]
        today = date.today().isoformat()
        if data != today: #если даты не совпадают
            async with aiosqlite.connect(DB) as db2:
                await db2.execute("""
                    UPDATE daily_progress
                    SET words_learned = 0
                """) #сброс изученных слов за день до 0
                await db2.commit()

            await db.execute("""
            UPDATE app_state
            SET value = ? WHERE key = 'last_reset_date'
            """, (today,))
            await db.commit()
            return True
        else:
            return False

#обновление счетчика дней до повторения каждый день
async def refresh_next_review_days():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        UPDATE users_words
        SET next_review = MAX(next_review - 1, 0)
                        """)
        await db.commit()

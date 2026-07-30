from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (Message, ReplyKeyboardMarkup, KeyboardButton,
                           InlineKeyboardMarkup, InlineKeyboardButton,
                           CallbackQuery)
import aiosqlite
import random
import requests
from handlers.ds_funcs import *
from create_words_db import *
from aiogram.fsm.context import FSMContext
from forms.SettingState import *
router = Router()

#///////////////ИЗУЧЕНИЕ///////////////////
#создание клавиатуры с кнопками под сообщением
def get_learn_inline_keyboard(word_id):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Знаю🟢", callback_data=f"know:{word_id}"), InlineKeyboardButton(text="Не знаю🔴", callback_data=f"unknown:{word_id}")],
            [InlineKeyboardButton(text="Показать примеры👁‍🗨", callback_data=f"show_examples:{word_id}")]
        ]
                 )
    return keyboard

#функция показа следующего слова(при изучении)
async def show_next_word_learn(message, user_id):
    daily_progress, daily_goal = await check_daily_progress(user_id)
    await message.answer(f"Сегодня вы выучили {daily_progress} слов🤟")
    if daily_progress == 1: #при изучении одного слова обновлять стрик
        streak = await update_streak(user_id) #обновление стрика
        await message.answer(f"Стрик:{streak}🔥")
    if daily_progress >= daily_goal:
        await message.answer("Вы выучили достаточно слов на сегодня 🎉")
        return

    word = await pull_word(user_id)
    if not word:
        await message.answer("Слов больше нет☹️")
        return
    rus = word[2]
    if any(char.isdigit() for char in rus):
        if rus.startswith("1."):
            first = rus.split("2.")[0]
            if "1)" in first:
                first = first = rus.split("2)")[0]#выделяет первое слово в 1. категории
        elif rus.startswith("1)"):
            first = rus.split("2)")[0]
        else:
            first = rus
    else:
        first = rus

    await message.answer(
        f"<b>{word[1]}</b> - {first}\n\nПолное значение: <tg-spoiler>{rus}</tg-spoiler>",
        reply_markup=get_learn_inline_keyboard(word[0]), parse_mode="HTML"
    )

@router.callback_query(lambda x: x.data.startswith("know:"))
async def known_word(callback: CallbackQuery):
    word_id = int(callback.data.split(":")[1])

    await add_word_to_learned(callback.from_user.id, word_id)
    #await upgrade_daily_progress(callback.from_user.id)

    await callback.answer()

    await show_next_word_learn(callback.message, callback.from_user.id)

@router.callback_query(lambda x: x.data.startswith("unknown:"))
async def unknown_word(callback: CallbackQuery):
    word_id = int(callback.data.split(":")[1])

    await add_word_to_users_words(callback.from_user.id, word_id)
    await upgrade_daily_progress(callback.from_user.id)

    await callback.answer()

    await show_next_word_learn(callback.message, callback.from_user.id)

#//////////////ПОВТОРЕНИЕ///////////////////////////
#создание клавиатуры со словами для повторения (1 правильное, 3 - нет)
async def get_repeat_inline_keyboard(word_id):
    word1, word2, word3 = await pull_random_wrong_words(word_id)
    correct = await get_word_by_id(word_id)
    answers = [("wrong", word1[0]), ("wrong", word2[0]), ("wrong", word3[0]), ("correct", correct[0])]
    print(correct)
    random.shuffle(answers)
    buttons = []
    for answer_type, text in answers:
        buttons.append(InlineKeyboardButton(text=text, callback_data=f"{answer_type}:{word_id}"))
    keyboard = InlineKeyboardMarkup(inline_keyboard=[buttons[:2], buttons[2:]])
    return keyboard

#функция показа следующего слова(при повторении)
async def show_next_word_repeat(message, user_id):
    word = await pull_word_to_repeat(user_id)
    if word:
        rus = word[2]
        if any(char.isdigit() for char in rus):
            if rus.startswith("1."):
                first = rus.split("2.")[0]
                if "1)" in first:
                    first = rus.split("2)")[0]  # выделяет первое слово в 1. категории
            elif rus.startswith("1)"):
                first = rus.split("2)")[0]
            else:
                first = rus
        else:
            first = rus

        await message.answer(f"Выберите верный вариант для следующего слова: {first}\n"
                             f"Полное значение: <tg-spoiler>{rus}</tg-spoiler>", parse_mode="HTML",
                             reply_markup=await get_repeat_inline_keyboard(word[0]))
    else:
        await message.answer("Нет слов для повторения сегодня")





#функция кнопки при неправильном повторении слова
@router.callback_query(lambda x: x.data.startswith("wrong:"))
async def wrong_word(callback: CallbackQuery):
    word_id = int(callback.data.split(":")[1])
    await callback.message.edit_reply_markup()#убирает кнопки
    await increase_wrong_count(callback.from_user.id, word_id)
    await callback.answer("Неверно ❌")
    await show_next_word_repeat(callback.message, callback.from_user.id)


#функция кнопки при правильном повторении слова
@router.callback_query(lambda x: x.data.startswith("correct:"))
async def correct_word(callback: CallbackQuery):
    word_id = int(callback.data.split(":")[1])
    await callback.message.edit_reply_markup()  # убирает кнопки
    res, correct_count = await increase_correct_count(callback.from_user.id, word_id)
    await callback.answer("Верно ✅")
    if not res:
        await add_word_to_learned(callback.from_user.id, word_id)
        await callback.message.answer("Слово добавлено к изученным")
    else:
        await callback.message.answer(f"Количество повторений слова♻️: {correct_count}")
    #await debug_repeat_words(callback.from_user.id)
    await show_next_word_repeat(callback.message, callback.from_user.id)


#функция кнопки при показе примера
@router.callback_query(lambda x: x.data.startswith("show_examples:"))
async def show_examples(callback: CallbackQuery):
    word_id = int(callback.data.split(":")[1])
    word = (await get_word_by_id(word_id))[0]
    url = "https://tatoeba.org/eng/api_v0/search"

    params = {
        "from": "eng",
        "query": "=" + word,
        "to": "none"

    }

    response = requests.get(url, params=params)
    data = response.json()

    sentences = [sentence["text"] for sentence in data["results"][:5]]
    bold_sents = []
    for sentence in sentences:
        sentence = sentence.replace(word, "<b><u>" + word + "</u></b>") #выделение жирным слова в примере
        sentence = sentence.replace(word.capitalize(), f"<b><u>{word.capitalize()}</u></b>")
        bold_sents.append(sentence)

    if not sentences:
        await callback.answer()
        await callback.message.answer("❌ Примеры для этого слова не найдены.")
        return
    await callback.message.answer("\n\n".join(bold_sents), parse_mode="HTML")
    await callback.answer()

#/////////////////////НАСТРОЙКИ////////////////////////
#клавиатура настроек
def get_settings_inline_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Изменить количество слов", callback_data="change_words_count")]
        ]
    )
    return keyboard

#изменение ежедневной цели с FSM
@router.callback_query(lambda x: x.data == "change_words_count")
async def change_words_count(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите новое количество слов")
    await state.set_state(SettingState.waiting_for_words_count)
    await callback.answer()

@router.message(SettingState.waiting_for_words_count)
async def process_words_count(message: Message, state: FSMContext):
    new_words_count = int(message.text)

    await change_daily_goal(new_words_count, message.from_user.id)
    await message.answer(f"Новое количество слов: {new_words_count}")
    await state.clear()

#////////////СТАРТ/////////////////////
@router.message(Command('start'))
async def start(message: Message):
    await message.answer("Привет. Напишите команду: /reg для регистрации🆔\n"
                         "/users - Показать пользователей в базе🚹\n"
                         "/learn - Учить новые слова📗\n"
                         "/repeat - Повторять слова📘\n"
                         "/repdif - Повторять сложные слова📕\n"
                         "/settings - Настройки⚙️\n"
                         "/stats - Статистика📊")



@router.message(Command('reg'))
async def reg(message: Message):

    res = await add_user(message.from_user.id, message.from_user.full_name)
    if res:
        await message.answer("Пользователь зареган✅")
        await init_user_progress(message.from_user.id)#создание записи о пользовательском ежедневном прогресса
    else:
        await message.answer("Пользователь уже существует❎")



@router.message(Command('learn'))
async def learn(message: Message):
    await show_next_word_learn(message, message.from_user.id)

@router.message(Command('repeat'))
async def repeat(message: Message):
    await show_next_word_repeat(message, message.from_user.id)


@router.message(Command('repdif'))
async def repdif(message: Message):
    words_str = ''
    words = await get_all_words_to_repeat(message.from_user.id)
    for i in words:
        if (i[4] + i[3] > 0) and i[3] / (i[4]+i[3]) < 0.6:
            #words_str += f'{i[1]} - <tg-spoiler>{i[2]}</tg-spoiler>, {i[3] / (i[4]+i[3])} ({i[3] / (i[4]+i[3]):.2f})\n'
            await message.answer(f'{i[1]} - <tg-spoiler>{i[2]}</tg-spoiler>, {i[3] / (i[4]+i[3])} ({i[3] / (i[4]+i[3]):.2f})\n', parse_mode="HTML")
    #await message.answer(words_str, parse_mode="HTML")



@router.message(Command('settings'))
async def settings(message: Message):
    await message.answer("Настройки:\n1.Изменить цель изучения слов в день", reply_markup=get_settings_inline_keyboard())


@router.message(Command('stats'))
async def stats(message: Message):
    known_words, acc = await get_stats(message.from_user.id)
    await message.answer(f"Слов знакомо: <b>{known_words}</b>💯, Процент правильных ответов:<b>{acc * 100:.2f}</b>", parse_mode="HTML")


    streak, last_streak_date = await get_streak(message.from_user.id)
    await message.answer(f"Текущий стрик:{streak}🔥")
    today = date.today().isoformat()
    if last_streak_date != today:
        await message.answer(f"Вы еще не изучали слов сегодня😔")
    else:
        await message.answer(f"Стрик сегодня уже обновлен😁🎉")

    words_to_repeat = await get_repeat_words_count(message.from_user.id)
    await message.answer(f"Слов для повторения сегодня:{words_to_repeat}🤓")
    all_words = await get_all_words_count()
    await message.answer(f"Процент изучения слов:<b>{(known_words/all_words) * 100:.2f}</b>%🏋🏼‍♂️", parse_mode="HTML")





#/////////////////////отладка//////////////////////////

@router.message(Command('init'))
async def init(message: Message):
    await init_users_db()
    await message.answer("BD users создана")
    await init_user_words_db()
    await message.answer("BD user_words создана")
    await init_daily_progress_db()
    await message.answer("BD daily_progress создана")
    await init_app_state_db()
    await message.answer("BD app_state создана")

@router.message(Command('users'))
async def users(message: Message):
    users = await get_users()
    if not users:
        await message.answer("В базе нет пользователей")
        return
    text = "Пользователи в базе\n\n"
    for user_id, full_name in users:
        text += f"- {full_name} - <code>{user_id}</code>\n"
    await message.answer(text, parse_mode="HTML")


# @router.message(Command('test'))
# async def test_db(message: Message):
#     words = await get_words()
#     if not words:
#         await message.answer("В базе нет слов")
#         return
#     text = "СЛОВА\n\n"
#     for en, ru in words:
#         text += f"- {en} - {ru}\n"
#     await message.answer(text, parse_mode="HTML")


@router.message(Command('refresh'))
async def refresh(message: Message):
    res = await refresh_daily_progress()
    if res:
        await message.answer("Информаци обновлена")
    else:
        await message.answer("Даты совпадают")

    await refresh_next_review_days()#обновление счетчика дней до повторения


async def debug_words():
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT COUNT(*) FROM words")
        print("WORDS:", await cur.fetchone())

        cur = await db.execute("SELECT COUNT(*) FROM users_words")
        print("USER_WORDS:", await cur.fetchone())






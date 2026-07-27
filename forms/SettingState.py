from aiogram.fsm.state import State, StatesGroup


#класс для заполнения полей пользователя
class SettingState(StatesGroup):
    waiting_for_words_count = State()
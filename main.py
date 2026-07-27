from os import getenv
import asyncio
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv
from handlers.routes import router


load_dotenv()
TOKEN = getenv("BOT")

dp = Dispatcher()#объект диспетчера

dp.include_router(router)



async def main(): #асинхроннная функция
    bot = Bot(token=TOKEN)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
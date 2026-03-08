from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command

from bot.services.ai import chat, chat_stream, clear_history
from bot.config import OWNER_CHAT_ID

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    if OWNER_CHAT_ID and message.from_user.id != OWNER_CHAT_ID:
        await message.answer("Этот бот — личный ассистент. Доступ закрыт.")
        return

    await message.answer(
        "Ассаляму алейкум, брат! Я твой личный ассистент.\n\n"
        "Я совмещаю в себе:\n"
        "- Психолога — объясню чётко, по факту\n"
        "- Исламского наставника — с опорой на Коран и Сунну\n"
        "- Личного помощника — помогу стать лучше на 1% каждый день\n\n"
        "Просто пиши мне что угодно.\n\n"
        "<b>Команды:</b>\n"
        "/today — привычки на сегодня (кнопками прямо здесь)\n"
        "/stats — детальная статистика\n"
        "/books — прогресс по книгам\n"
        "/skills — прогресс по навыкам\n"
        "/dua — дуа на день\n"
        "/clear — очистить историю диалога\n\n"
        "🤖 Автоматически: утро 07:00, день 13:00, вечер 21:00, воскресенье 20:00 — еженедельный отчёт",
        parse_mode="HTML"
    )


@router.message(Command("clear"))
async def cmd_clear(message: Message):
    clear_history(message.from_user.id)
    await message.answer("История очищена. Начинаем с чистого листа, ин шаа Аллах.")


@router.message(Command("dua"))
async def cmd_dua(message: Message):
    sent = await message.answer("⏳")

    async def update(text: str):
        try:
            await sent.edit_text(text)
        except Exception:
            pass

    await chat_stream(
        message.from_user.id,
        "Дай мне дуа на сегодняшний день с переводом и транскрипцией. Объясни когда и зачем её читать.",
        update,
    )


@router.message(F.text)
async def handle_message(message: Message):
    if OWNER_CHAT_ID and message.from_user.id != OWNER_CHAT_ID:
        return

    # Send placeholder immediately so user sees reaction at once
    sent = await message.answer("⏳")

    async def update(text: str):
        try:
            # Escape nothing — send as plain text to avoid parse errors mid-stream
            await sent.edit_text(text)
        except Exception:
            pass  # ignore "message not modified" etc.

    try:
        final = await chat_stream(message.from_user.id, message.text, update)
        # Ensure final full text is shown
        if len(final) > 4096:
            await sent.edit_text(final[:4096])
            rest = final[4096:]
            while rest:
                await message.answer(rest[:4096])
                rest = rest[4096:]
        else:
            await sent.edit_text(final)
    except Exception as e:
        await sent.edit_text(f"Ошибка: {e}")

"""Inline keyboard handler — mark habits done/undone directly from Telegram."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from aiogram import Router, F
from bot.config import WEB_URL
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from web.database import get_habits, get_habit_log, toggle_habit, get_daily_score, get_streak

router = Router()


def build_habits_keyboard(date_str: str) -> InlineKeyboardMarkup:
    """Build inline keyboard with all habits for a given date."""
    habits = get_habits()
    log = get_habit_log(date_str)

    buttons = []
    done_count = 0
    for h in habits:
        done = log.get(h["id"]) == 1
        if done:
            done_count += 1
        mark = "✅" if done else "⬜"
        buttons.append([InlineKeyboardButton(
            text=f"{mark} {h['icon']} {h['name']}",
            callback_data=f"ht:{h['id']}:{date_str}"
        )])

    total = len(habits)
    pct = round(done_count / total * 100) if total else 0
    # bottom row: score + open web
    buttons.append([
        InlineKeyboardButton(text=f"📊 {done_count}/{total} — {pct}%", callback_data="ht_noop"),
        InlineKeyboardButton(text="🌐 Сайт", url=WEB_URL),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.callback_query(F.data.startswith("ht:"))
async def cb_toggle_habit(callback: CallbackQuery):
    parts = callback.data.split(":")
    habit_id = int(parts[1])
    date_str = parts[2]

    log = get_habit_log(date_str)
    current = log.get(habit_id, 0)
    new_done = 0 if current == 1 else 1
    toggle_habit(habit_id, date_str, new_done)

    score = get_daily_score(date_str)
    streak = get_streak()

    try:
        await callback.message.edit_reply_markup(
            reply_markup=build_habits_keyboard(date_str)
        )
    except Exception:
        pass  # message too old or not changed

    action = "✅ Готово!" if new_done == 1 else "↩️ Снято"
    await callback.answer(f"{action}  {score:.0f}% | 🔥{streak} дней")


@router.callback_query(F.data == "ht_noop")
async def cb_noop(callback: CallbackQuery):
    await callback.answer()

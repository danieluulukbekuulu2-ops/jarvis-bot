from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from datetime import date
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from web.database import (
    get_habits, get_habit_log, get_daily_score, get_streak,
    get_books, get_learning, toggle_habit
)
from bot.handlers.habits_inline import build_habits_keyboard

router = Router()


def _today():
    return date.today().isoformat()


@router.message(Command("today"))
async def cmd_today(message: Message):
    today = _today()
    score = get_daily_score(today)
    streak = get_streak()
    habits = get_habits()
    log = get_habit_log(today)
    done = sum(1 for h in habits if log.get(h["id"]) == 1)

    emoji = "🟢" if score >= 70 else "🟡" if score >= 40 else "🔴"
    msg = (
        f"{emoji} <b>Привычки на сегодня</b>\n\n"
        f"📊 {done}/{len(habits)} — <b>{score:.0f}%</b>  🔥 {streak} дней\n\n"
        f"Нажимай чтобы отметить:"
    )
    kb = build_habits_keyboard(today)
    await message.answer(msg, parse_mode="HTML", reply_markup=kb)


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    score = get_daily_score(_today())
    streak = get_streak()
    habits = get_habits()
    log = get_habit_log(_today())
    done = sum(1 for h in habits if log.get(h["id"]) == 1)

    emoji = "🟢" if score >= 70 else "🟡" if score >= 40 else "🔴"
    text = (
        f"{emoji} <b>Сегодняшний прогресс</b>\n\n"
        f"📊 Score: <b>{score:.0f}%</b> ({done}/{len(habits)} привычек)\n"
        f"🔥 Streak: <b>{streak} дней</b>\n\n"
    )

    # group by category
    cats = {}
    for h in habits:
        cats.setdefault(h["category"], []).append(h)

    for cat, hs in cats.items():
        cat_done = sum(1 for h in hs if log.get(h["id"]) == 1)
        text += f"<b>{cat}</b> ({cat_done}/{len(hs)})\n"
        for h in hs:
            check = "✅" if log.get(h["id"]) == 1 else "⬜"
            text += f"  {check} {h['icon']} {h['name']}\n"
        text += "\n"

    text += "Открыть трекер: http://localhost:8000"
    await message.answer(text, parse_mode="HTML")


@router.message(Command("books"))
async def cmd_books(message: Message):
    books = get_books()
    reading = [b for b in books if b["status"] == "reading"]
    finished = [b for b in books if b["status"] == "finished"]

    text = "📚 <b>Книги</b>\n\n"
    if reading:
        text += "<b>Читаю сейчас:</b>\n"
        for b in reading:
            pct = int(b["current_page"] / b["total_pages"] * 100) if b["total_pages"] else 0
            bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
            text += f"📖 {b['title']} — {b['author']}\n"
            text += f"   [{bar}] {pct}% ({b['current_page']}/{b['total_pages']})\n\n"
    else:
        text += "Нет активных книг.\n\n"

    text += f"✅ Прочитано всего: {len(finished)} книг"
    await message.answer(text, parse_mode="HTML")


@router.message(Command("skills"))
async def cmd_skills(message: Message):
    skills = get_learning()
    if not skills:
        await message.answer("Навыки не добавлены. Открой http://localhost:8000")
        return

    text = "🧠 <b>Навыки</b>\n\n"
    for s in skills:
        pct = int(s["hours_total"] / s["target_hours"] * 100) if s["target_hours"] else 0
        bar = "█" * (pct // 10) + "░" * (10 - pct // 10)
        cat_label = f"({s['category']})" if s['category'] else ""
        text += f"<b>{s['skill']}</b> {cat_label}\n"
        text += f"[{bar}] {s['hours_total']:.1f}ч / {s['target_hours']}ч цель\n\n"

    await message.answer(text, parse_mode="HTML")

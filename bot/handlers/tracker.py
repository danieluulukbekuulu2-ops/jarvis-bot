"""All progress-tracking commands — fully Telegram-native, no web links."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import date

from web.database import (
    get_habits, get_habit_log, get_daily_score, get_streak,
    get_books, get_learning, get_scores_range, get_mood,
    add_book, update_book, add_learning, log_learning, save_mood,
    get_total_good_days,
)
from bot.handlers.habits_inline import build_habits_keyboard, progress_bar

router = Router()

# ─── Level system ────────────────────────────────────────────────────────────
LEVELS = [
    (0,  "Новичок",       "🌱", "Только начинаешь путь"),
    (7,  "Практикующий",  "📗", "Привычки входят в жизнь"),
    (21, "Стойкий",       "⚡", "21 день — нейронные связи укрепились"),
    (50, "Воин",          "🗡", "Дисциплина стала характером"),
    (90, "Легенда",       "👑", "90 дней — ты переписал себя"),
]

def get_level_info(total_days: int):
    level, name, icon, desc = 1, "Новичок", "🌱", ""
    for i, (thr, n, ico, d) in enumerate(LEVELS):
        if total_days >= thr:
            level, name, icon, desc = i + 1, n, ico, d
    next_thr = None
    for thr, _, _, _ in LEVELS:
        if total_days < thr:
            next_thr = thr
            break
    return level, name, icon, desc, next_thr


def _today() -> str:
    return date.today().isoformat()


def _fmt_bar(done: int, total: int, width: int = 10) -> str:
    return progress_bar(done, total, width)


# ─── FSM States ──────────────────────────────────────────────────────────────
class MoodState(StatesGroup):
    mood    = State()
    energy  = State()
    gratitude = State()
    notes   = State()


class AddBookState(StatesGroup):
    waiting = State()


class UpdateBookState(StatesGroup):
    book_id = State()
    page    = State()


class AddSkillState(StatesGroup):
    waiting = State()


class LogSkillState(StatesGroup):
    skill_id = State()
    hours    = State()


# ─── /today ──────────────────────────────────────────────────────────────────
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
        f"📊 {done}/{len(habits)} · <b>{score:.0f}%</b>  🔥 {streak} дней\n\n"
        f"Нажимай чтобы отметить:"
    )
    kb = build_habits_keyboard(today)
    await message.answer(msg, parse_mode="HTML", reply_markup=kb)


# ─── /stats ──────────────────────────────────────────────────────────────────
@router.message(Command("stats"))
async def cmd_stats(message: Message):
    today = _today()
    score = get_daily_score(today)
    streak = get_streak()
    total_days = get_total_good_days()
    level, lvl_name, lvl_icon, lvl_desc, next_thr = get_level_info(total_days)
    habits = get_habits()
    log = get_habit_log(today)
    done_habits = [h for h in habits if log.get(h["id"]) == 1]
    done_count = len(done_habits)

    score_emoji = "🟢" if score >= 70 else "🟡" if score >= 40 else "🔴"
    big_bar = _fmt_bar(done_count, len(habits), 14)

    # Level XP bar
    prev_thr = LEVELS[level - 1][0]
    if next_thr:
        span = next_thr - prev_thr
        xp_now = total_days - prev_thr
        xp_bar = _fmt_bar(xp_now, span, 10)
        xp_label = f"{xp_now}/{span} до уровня {level + 1}"
    else:
        xp_bar = "▓" * 10
        xp_label = "Максимальный уровень"

    lines = [
        f"{score_emoji} <b>Статистика — {date.today().strftime('%d.%m.%Y')}</b>",
        "",
        f"{lvl_icon} <b>{lvl_name}</b> · Уровень {level}",
        f"[{xp_bar}] {xp_label}",
        f"📅 Хороших дней всего: {total_days}",
        "",
        f"<b>Сегодня:</b> [{big_bar}] {done_count}/{len(habits)} · {score:.0f}%",
        f"🔥 Streak: <b>{streak} дней</b>",
        "",
        "<b>По категориям:</b>",
    ]

    # Group habits by category
    cats: dict[str, list] = {}
    for h in habits:
        cats.setdefault(h["category"], []).append(h)

    CAT_ICONS = {
        "Дин": "🕌", "Здоровье": "💪", "Развитие": "📚",
        "Мышление": "🧠", "Дисциплина": "⚡", "Кожа": "✨", "Лукс": "💎",
    }
    for cat, hs in cats.items():
        cat_done = sum(1 for h in hs if log.get(h["id"]) == 1)
        bar = _fmt_bar(cat_done, len(hs), 8)
        ico = CAT_ICONS.get(cat, "•")
        lines.append(f"{ico} <b>{cat}</b> [{bar}] {cat_done}/{len(hs)}")
        for h in hs:
            check = "✅" if log.get(h["id"]) == 1 else "⬜"
            lines.append(f"  {check} {h['icon']} {h['name']}")

    await message.answer("\n".join(lines), parse_mode="HTML")


# ─── /week ───────────────────────────────────────────────────────────────────
@router.message(Command("week"))
async def cmd_week(message: Message):
    scores = get_scores_range(7)
    streak = get_streak()
    avg = sum(d["score"] for d in scores) / len(scores) if scores else 0

    emoji = "🟢" if avg >= 70 else "🟡" if avg >= 50 else "🔴"
    days_ok = sum(1 for d in scores if d["score"] >= 50)

    lines = [
        f"📅 <b>Итоги 7 дней</b>",
        "",
        f"{emoji} Средний score: <b>{avg:.0f}%</b>",
        f"🔥 Streak: <b>{streak} дней</b>",
        f"✅ Хороших дней (≥50%): <b>{days_ok}/7</b>",
        "",
        "<b>По дням:</b>",
    ]

    DAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    from datetime import datetime, timedelta
    for d in scores:
        s = d["score"]
        bar = _fmt_bar(round(s), 100, 8)
        e = "🟢" if s >= 70 else "🟡" if s >= 50 else "🔴"
        dt = datetime.fromisoformat(d["date"])
        day_name = DAY_NAMES[dt.weekday()]
        lines.append(f"{e} {day_name} {dt.strftime('%d.%m')}  [{bar}] {s:.0f}%")

    await message.answer("\n".join(lines), parse_mode="HTML")


# ─── /level ──────────────────────────────────────────────────────────────────
@router.message(Command("level"))
async def cmd_level(message: Message):
    total_days = get_total_good_days()
    streak = get_streak()
    level, name, icon, desc, next_thr = get_level_info(total_days)

    prev_thr = LEVELS[level - 1][0]
    if next_thr:
        span = next_thr - prev_thr
        xp_now = total_days - prev_thr
        xp_bar = _fmt_bar(xp_now, span, 14)
        xp_line = f"[{xp_bar}] {xp_now}/{span} дней до уровня {level + 1}"
        next_name = LEVELS[level][1] if level < len(LEVELS) else name
        next_line = f"Следующий уровень: <b>{next_name}</b> ({next_thr} хороших дней)"
    else:
        xp_bar = "▓" * 14
        xp_line = f"[{xp_bar}] Максимальный уровень!"
        next_line = "Ты достиг вершины. МашАллах 👑"

    lines = [
        f"{icon} <b>{name}</b> · Уровень {level}",
        f"<i>{desc}</i>",
        "",
        xp_line,
        "",
        f"📅 Хороших дней (≥50%): <b>{total_days}</b>",
        f"🔥 Текущий streak: <b>{streak} дней</b>",
        "",
        next_line,
        "",
        "<b>Все уровни:</b>",
    ]
    for i, (thr, n, ico, d) in enumerate(LEVELS):
        check = "✅" if total_days >= thr else "🔒"
        lines.append(f"{check} {ico} <b>{n}</b> — {thr}+ дней")

    await message.answer("\n".join(lines), parse_mode="HTML")


# ─── /books ──────────────────────────────────────────────────────────────────
@router.message(Command("books"))
async def cmd_books(message: Message):
    books = get_books()
    reading = [b for b in books if b["status"] == "reading"]
    finished = [b for b in books if b["status"] == "finished"]

    lines = ["📚 <b>Книги</b>", ""]

    if reading:
        lines.append("<b>Читаю сейчас:</b>")
        for b in reading:
            pct = int(b["current_page"] / b["total_pages"] * 100) if b["total_pages"] else 0
            bar = _fmt_bar(b["current_page"], b["total_pages"] or 1, 10)
            lines.append(
                f"📖 <b>#{b['id']}</b> {b['title']} — {b['author']}\n"
                f"   [{bar}] {pct}% · стр. {b['current_page']}/{b['total_pages']}"
            )
    else:
        lines.append("Нет активных книг.")

    lines.append("")
    lines.append(f"✅ Прочитано всего: <b>{len(finished)}</b> книг")
    if finished:
        for b in finished[-3:]:  # last 3
            lines.append(f"  📗 {b['title']}")

    lines += [
        "",
        "• <code>/addbook</code> — добавить книгу",
        "• <code>/updatebook</code> — обновить страницу",
    ]
    await message.answer("\n".join(lines), parse_mode="HTML")


# ─── /addbook ────────────────────────────────────────────────────────────────
@router.message(Command("addbook"))
async def cmd_addbook(message: Message, state: FSMContext):
    await state.set_state(AddBookState.waiting)
    await message.answer(
        "📖 <b>Добавить книгу</b>\n\n"
        "Напиши в формате:\n"
        "<code>Название | Автор | Страниц</code>\n\n"
        "Пример: <code>Атомные привычки | Джеймс Клир | 320</code>\n\n"
        "Или /cancel для отмены.",
        parse_mode="HTML"
    )


@router.message(AddBookState.waiting)
async def addbook_receive(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Отменено.")
        return
    parts = [p.strip() for p in message.text.split("|")]
    if len(parts) < 2:
        await message.answer("Формат: <code>Название | Автор | Страниц</code>", parse_mode="HTML")
        return
    title = parts[0]
    author = parts[1] if len(parts) > 1 else ""
    pages = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
    add_book(title, author, pages)
    await state.clear()
    await message.answer(
        f"✅ Книга добавлена!\n\n📖 <b>{title}</b> — {author}\n{pages} страниц",
        parse_mode="HTML"
    )


# ─── /updatebook ─────────────────────────────────────────────────────────────
@router.message(Command("updatebook"))
async def cmd_updatebook(message: Message, state: FSMContext):
    books = [b for b in get_books() if b["status"] == "reading"]
    if not books:
        await message.answer("Нет активных книг. Сначала добавь через /addbook")
        return

    buttons = []
    for b in books:
        pct = int(b["current_page"] / b["total_pages"] * 100) if b["total_pages"] else 0
        buttons.append([InlineKeyboardButton(
            text=f"📖 {b['title']} ({pct}%)",
            callback_data=f"upd_book:{b['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="✕ Отмена", callback_data="upd_book:cancel")])
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("Выбери книгу:", reply_markup=kb)
    await state.set_state(UpdateBookState.book_id)


@router.callback_query(F.data.startswith("upd_book:"), UpdateBookState.book_id)
async def updatebook_select(callback: CallbackQuery, state: FSMContext):
    val = callback.data.split(":")[1]
    if val == "cancel":
        await state.clear()
        await callback.message.edit_text("Отменено.")
        return
    book_id = int(val)
    books = get_books()
    book = next((b for b in books if b["id"] == book_id), None)
    if not book:
        await state.clear()
        await callback.answer("Книга не найдена")
        return
    await state.update_data(book_id=book_id, book_title=book["title"], total=book["total_pages"])
    await state.set_state(UpdateBookState.page)
    await callback.message.edit_text(
        f"📖 <b>{book['title']}</b>\n\n"
        f"Текущая страница: {book['current_page']}/{book['total_pages']}\n\n"
        f"Напиши номер новой страницы (или /done если закончил):",
        parse_mode="HTML"
    )


@router.message(UpdateBookState.page)
async def updatebook_page(message: Message, state: FSMContext):
    data = await state.get_data()
    book_id = data["book_id"]
    title = data["book_title"]
    total = data["total"]

    if message.text == "/done":
        update_book(book_id, total, status="finished")
        await state.clear()
        await message.answer(f"🎉 МашАллах! Книга <b>{title}</b> прочитана!", parse_mode="HTML")
        return

    if not message.text.isdigit():
        await message.answer("Напиши число страницы или /done")
        return

    page = int(message.text)
    update_book(book_id, page)
    pct = int(page / total * 100) if total else 0
    bar = _fmt_bar(page, total or 1, 12)
    await state.clear()
    await message.answer(
        f"✅ Обновлено!\n\n📖 <b>{title}</b>\n[{bar}] {pct}% · стр. {page}/{total}",
        parse_mode="HTML"
    )


# ─── /skills ─────────────────────────────────────────────────────────────────
@router.message(Command("skills"))
async def cmd_skills(message: Message):
    skills = get_learning()
    if not skills:
        await message.answer(
            "🧠 <b>Навыки</b>\n\nНавыки не добавлены.\n\n"
            "• <code>/addskill</code> — добавить навык",
            parse_mode="HTML"
        )
        return

    lines = ["🧠 <b>Навыки</b>", ""]
    for s in skills:
        pct = int(s["hours_total"] / s["target_hours"] * 100) if s["target_hours"] else 0
        bar = _fmt_bar(s["hours_total"], s["target_hours"] or 1, 10)
        cat = f" ({s['category']})" if s["category"] else ""
        lines.append(
            f"<b>#{s['id']} {s['skill']}</b>{cat}\n"
            f"[{bar}] {s['hours_total']:.1f}ч / {s['target_hours']:.0f}ч · {pct}%"
        )

    lines += [
        "",
        "• <code>/addskill</code> — добавить навык",
        "• <code>/logskill</code> — записать часы",
    ]
    await message.answer("\n".join(lines), parse_mode="HTML")


# ─── /addskill ───────────────────────────────────────────────────────────────
@router.message(Command("addskill"))
async def cmd_addskill(message: Message, state: FSMContext):
    await state.set_state(AddSkillState.waiting)
    await message.answer(
        "🧠 <b>Добавить навык</b>\n\n"
        "Напиши в формате:\n"
        "<code>Навык | Категория | Цель часов</code>\n\n"
        "Примеры:\n"
        "<code>Python | Программирование | 100</code>\n"
        "<code>Английский | Языки | 200</code>\n\n"
        "Или /cancel для отмены.",
        parse_mode="HTML"
    )


@router.message(AddSkillState.waiting)
async def addskill_receive(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Отменено.")
        return
    parts = [p.strip() for p in message.text.split("|")]
    skill = parts[0]
    category = parts[1] if len(parts) > 1 else ""
    target = float(parts[2]) if len(parts) > 2 and parts[2].strip().replace(".", "").isdigit() else 100.0
    add_learning(skill, category, target)
    await state.clear()
    await message.answer(
        f"✅ Навык добавлен!\n\n🧠 <b>{skill}</b>"
        f"{f' ({category})' if category else ''}\nЦель: {target:.0f} часов",
        parse_mode="HTML"
    )


# ─── /logskill ───────────────────────────────────────────────────────────────
@router.message(Command("logskill"))
async def cmd_logskill(message: Message, state: FSMContext):
    skills = get_learning()
    if not skills:
        await message.answer("Навыки не добавлены. Сначала /addskill")
        return

    buttons = []
    for s in skills:
        pct = int(s["hours_total"] / s["target_hours"] * 100) if s["target_hours"] else 0
        buttons.append([InlineKeyboardButton(
            text=f"🧠 {s['skill']} ({pct}%)",
            callback_data=f"log_skill:{s['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="✕ Отмена", callback_data="log_skill:cancel")])
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("Выбери навык:", reply_markup=kb)
    await state.set_state(LogSkillState.skill_id)


@router.callback_query(F.data.startswith("log_skill:"), LogSkillState.skill_id)
async def logskill_select(callback: CallbackQuery, state: FSMContext):
    val = callback.data.split(":")[1]
    if val == "cancel":
        await state.clear()
        await callback.message.edit_text("Отменено.")
        return
    skill_id = int(val)
    skills = get_learning()
    skill = next((s for s in skills if s["id"] == skill_id), None)
    if not skill:
        await state.clear()
        await callback.answer("Навык не найден")
        return
    await state.update_data(skill_id=skill_id, skill_name=skill["skill"])
    await state.set_state(LogSkillState.hours)
    await callback.message.edit_text(
        f"🧠 <b>{skill['skill']}</b>\n\n"
        f"Всего часов: {skill['hours_total']:.1f} / {skill['target_hours']:.0f}\n\n"
        f"Сколько часов записать? (можно дробное: 0.5, 1.5):",
        parse_mode="HTML"
    )


@router.message(LogSkillState.hours)
async def logskill_hours(message: Message, state: FSMContext):
    data = await state.get_data()
    try:
        hours = float(message.text.replace(",", "."))
    except ValueError:
        await message.answer("Напиши число, например: 1 или 0.5")
        return

    log_learning(data["skill_id"], hours, "")
    skills = get_learning()
    skill = next((s for s in skills if s["id"] == data["skill_id"]), None)
    await state.clear()
    if skill:
        pct = int(skill["hours_total"] / skill["target_hours"] * 100) if skill["target_hours"] else 0
        bar = _fmt_bar(skill["hours_total"], skill["target_hours"] or 1, 12)
        await message.answer(
            f"✅ Записано {hours:.1f}ч!\n\n"
            f"🧠 <b>{skill['skill']}</b>\n"
            f"[{bar}] {skill['hours_total']:.1f}ч / {skill['target_hours']:.0f}ч · {pct}%",
            parse_mode="HTML"
        )
    else:
        await message.answer(f"✅ Записано {hours:.1f} часов!")


# ─── /mood ───────────────────────────────────────────────────────────────────
@router.message(Command("mood"))
async def cmd_mood(message: Message, state: FSMContext):
    today = _today()
    existing = get_mood(today)

    if existing:
        await message.answer(
            f"💭 <b>Состояние на сегодня уже записано</b>\n\n"
            f"😊 Настроение: <b>{existing['mood']}/10</b>\n"
            f"⚡ Энергия: <b>{existing['energy']}/10</b>\n"
            f"{'🙏 ' + existing['gratitude'] if existing['gratitude'] else ''}\n\n"
            f"Хочешь обновить? Напиши снова:",
            parse_mode="HTML"
        )

    await state.set_state(MoodState.mood)
    await message.answer(
        "💭 <b>Как твоё настроение?</b>\n\n"
        "Оцени от 1 до 10:\n"
        "1 = очень плохо · 10 = отлично\n\n"
        "Напиши число:",
        parse_mode="HTML"
    )


@router.message(MoodState.mood)
async def mood_get_mood(message: Message, state: FSMContext):
    if not message.text.isdigit() or not (1 <= int(message.text) <= 10):
        await message.answer("Напиши число от 1 до 10")
        return
    await state.update_data(mood=int(message.text))
    await state.set_state(MoodState.energy)
    await message.answer(
        "⚡ <b>Какой уровень энергии?</b>\n\n"
        "1 = совсем нет сил · 10 = полон энергии:",
        parse_mode="HTML"
    )


@router.message(MoodState.energy)
async def mood_get_energy(message: Message, state: FSMContext):
    if not message.text.isdigit() or not (1 <= int(message.text) <= 10):
        await message.answer("Напиши число от 1 до 10")
        return
    await state.update_data(energy=int(message.text))
    await state.set_state(MoodState.gratitude)
    await message.answer(
        "🙏 <b>3 вещи за которые благодарен сегодня</b>\n\n"
        "Напиши их одной строкой или /skip чтобы пропустить:",
        parse_mode="HTML"
    )


@router.message(MoodState.gratitude)
async def mood_get_gratitude(message: Message, state: FSMContext):
    gratitude = "" if message.text == "/skip" else message.text
    await state.update_data(gratitude=gratitude)
    await state.set_state(MoodState.notes)
    await message.answer(
        "📝 <b>Заметки / размышления дня</b>\n\n"
        "Напиши что угодно или /skip:",
        parse_mode="HTML"
    )


@router.message(MoodState.notes)
async def mood_get_notes(message: Message, state: FSMContext):
    data = await state.get_data()
    notes = "" if message.text == "/skip" else message.text
    today = _today()
    save_mood(today, data["mood"], data["energy"], data["gratitude"], notes)
    await state.clear()

    mood_bar = _fmt_bar(data["mood"], 10, 10)
    energy_bar = _fmt_bar(data["energy"], 10, 10)
    mood_emoji = "😊" if data["mood"] >= 7 else "😐" if data["mood"] >= 4 else "😔"
    energy_emoji = "⚡" if data["energy"] >= 7 else "🔋" if data["energy"] >= 4 else "😴"

    lines = [
        f"✅ <b>Состояние сохранено</b>",
        "",
        f"{mood_emoji} Настроение: [{mood_bar}] {data['mood']}/10",
        f"{energy_emoji} Энергия:    [{energy_bar}] {data['energy']}/10",
    ]
    if data["gratitude"]:
        lines += ["", f"🙏 <i>{data['gratitude']}</i>"]
    if notes:
        lines += ["", f"📝 <i>{notes}</i>"]
    lines += ["", "БаракАллаху фик, брат. Альхамдулиллях 🤲"]

    await message.answer("\n".join(lines), parse_mode="HTML")

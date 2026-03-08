"""Daily/weekly scheduler — morning, midday, evening, weekly check."""
import logging
import random
from datetime import date, datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot

from bot.config import OWNER_CHAT_ID, WEB_URL
from bot.services.ai import chat as ai_chat

log = logging.getLogger(__name__)


def _get_db_data():
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
    from web.database import get_daily_score, get_habits, get_habit_log, get_streak
    today = date.today().isoformat()
    score = get_daily_score(today)
    habits = get_habits()
    log_data = get_habit_log(today)
    streak = get_streak()
    missed = [h for h in habits if log_data.get(h["id"]) != 1]
    done = [h for h in habits if log_data.get(h["id"]) == 1]
    return score, habits, done, missed, streak


PUNISHMENTS = [
    # Исламские
    "Прочитай суру Аль-Мульк (67) полностью и напиши 3 урока из неё своими словами. Это займёт 20 минут — зато ты запомнишь её смысл навсегда.",
    "Выучи наизусть Аят аль-Курси (2:255) — один из величайших аятов. Повторяй пока не запомнишь без ошибок. Потом объясни его смысл вслух.",
    "Найди 1 хадис о дисциплине или времени, выпиши его от руки и напиши под ним — как применить его к твоей жизни сегодня.",
    "Сделай 2 ракаата намаза Тахаджуд прямо сейчас + 5 минут тихого дуа. Поговори с Аллахом честно о своей лени.",

    # Интеллектуальные
    "Прочитай одну главу из книги которую сейчас читаешь. После — запиши 3 главные мысли и 1 вещь которую применишь завтра.",
    "Выучи 10 новых слов на английском (можно через Quizlet или записать вручную). Составь с каждым предложение на русском.",
    "Посмотри одно видео TED Talk (15-20 минут) на тему саморазвития или науки. Запиши 3 идеи которые тебя зацепили.",
    "Напиши от руки план своей жизни на 1 год: 5 целей, почему они важны, и первый конкретный шаг к каждой.",

    # Психологические
    "Напиши письмо себе будущему (через 5 лет). Опиши кем ты хочешь быть и что для этого делаешь прямо сейчас.",
    "Выпиши 5 своих сильных сторон и 3 слабости. Для каждой слабости — конкретный план как её устранить за 30 дней.",
    "Проведи 15 минут в полной тишине без телефона. Думай только о своих целях. Потом запиши всё что пришло в голову.",
    "Напиши честный разбор: почему сегодня сорвался? Что за этим стоит — усталость, страх, прокрастинация? Как предотвратить завтра?",

    # Физические + осознанные
    "30 минут прогулки пешком на свежем воздухе — без музыки и телефона. Просто думай и наблюдай. После — напиши одну мысль которая пришла.",
    "Сделай растяжку всего тела (10 минут) + дыхательные упражнения (5 минут). Запиши как изменилось твоё состояние до и после.",

    # Навыки
    "Потрать 30 минут на один из своих навыков из трекера — осознанно, без отвлечений. Запиши что именно практиковал.",
    "Напиши краткий конспект самого важного что узнал за последнюю неделю — по любой теме. Минимум 1 страница.",
]

MORNING_VERSES = [
    ("«Скажи: О Мой Раб, который преступил против самого себя — не отчаивайся в милости Аллаха»", "39:53"),
    ("«Аллах не возлагает на человека больше, чем тот может вынести»", "2:286"),
    ("«После каждой трудности будет облегчение»", "94:6"),
    ("«Воистину, вместе с трудностью — лёгкость»", "94:5"),
    ("«Кто встал на путь поиска знания — Аллах облегчит ему путь в Рай»", "Муслим"),
    ("«Крепко держитесь за верёвку Аллаха все вместе и не разделяйтесь»", "3:103"),
]


async def morning_reminder(bot: Bot):
    """Runs at 07:00 — morning motivation with habit checklist."""
    if not OWNER_CHAT_ID:
        return
    try:
        from web.database import get_streak
        from bot.handlers.habits_inline import build_habits_keyboard
        streak = get_streak()
        verse, ref = random.choice(MORNING_VERSES)
        today = date.today().isoformat()

        msg = (
            f"🌅 <b>Bismillah! Доброе утро.</b>\n\n"
            f"{verse}\n<i>— Коран/Сунна, {ref}</i>\n\n"
            f"🔥 Streak: <b>{streak} дней</b>\n\n"
            f"<b>Привычки на сегодня — отмечай прямо здесь:</b>"
        )
        kb = build_habits_keyboard(today)
        await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        log.error(f"Morning reminder failed: {e}")


async def midday_check(bot: Bot):
    """Runs at 13:00 — nudge if progress is low."""
    if not OWNER_CHAT_ID:
        return
    try:
        from bot.handlers.habits_inline import build_habits_keyboard
        score, habits, done, missed, streak = _get_db_data()
        if score >= 40:
            return  # going well, no need to disturb

        today = date.today().isoformat()
        missed_names = ", ".join(h["icon"] + " " + h["name"] for h in missed[:6])

        msg = (
            f"⏰ <b>Середина дня — проверка!</b>\n\n"
            f"📊 Прогресс: <b>{score:.0f}%</b> ({len(done)}/{len(habits)} привычек)\n\n"
            f"Ещё не сделано: {missed_names}\n\n"
            f"Пока не поздно — отметь что выполнил:"
        )
        kb = build_habits_keyboard(today)
        await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        log.error(f"Midday check failed: {e}")


async def evening_check(bot: Bot):
    """Runs at 21:00 — daily report + punishment if needed."""
    if not OWNER_CHAT_ID:
        return
    try:
        from bot.handlers.habits_inline import build_habits_keyboard
        score, habits, done, missed, streak = _get_db_data()
        today_fmt = date.today().strftime("%d.%m.%Y")
        today = date.today().isoformat()

        if score >= 80:
            msg = (
                f"🌟 <b>МашАллах! {today_fmt}</b>\n\n"
                f"Score: <b>{score:.0f}%</b> — отличный день!\n"
                f"🔥 Streak: {streak} дней подряд\n\n"
                f"✅ Выполнено {len(done)}/{len(habits)} привычек\n\n"
                f"БаракАллаху фик, брат. Так держать! 💪\n"
                f"Аллах видит твои усилия."
            )
            await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML")

        elif score >= 50:
            missed_names = ", ".join(h["name"] for h in missed[:5])
            msg = (
                f"🟡 <b>Неплохо, но можно лучше — {today_fmt}</b>\n\n"
                f"Score: <b>{score:.0f}%</b>\n"
                f"✅ Выполнено: {len(done)}/{len(habits)}\n"
                f"❌ Пропущено: {missed_names}\n\n"
                f"Завтра закрой эти пробелы. Не позволяй лени побеждать.\n\n"
                f"Успеешь отметить до полуночи:"
            )
            kb = build_habits_keyboard(today)
            await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML", reply_markup=kb)

        else:
            # Bad day — punishment
            punishment = random.choice(PUNISHMENTS)
            missed_deen = [h for h in missed if h["category"] == "Дин"]
            missed_names = "\n".join(f"  ❌ {h['icon']} {h['name']}" for h in missed[:8])

            deen_warning = ""
            if missed_deen:
                missed_deen_names = ", ".join(h["name"] for h in missed_deen)
                deen_warning = (
                    f"\n⚠️ <b>Пропущены обязательства перед Аллахом:</b>\n"
                    f"  {missed_deen_names}\n"
                    f"«Поистине, намаз предписан верующим в определённое время» (4:103)\n"
                )

            msg = (
                f"🔴 <b>Плохой день. Будь честен — {today_fmt}</b>\n\n"
                f"Score: <b>{score:.0f}%</b> — ниже нормы\n"
                f"✅ Выполнено: {len(done)}/{len(habits)}\n\n"
                f"<b>Пропущено:</b>\n{missed_names}\n"
                f"{deen_warning}\n"
                f"📚 <b>Твоё задание-наказание:</b>\n{punishment}\n\n"
                f"Дисциплина сейчас = свобода потом.\n"
                f"«Аллах не меняет положения людей, пока они сами не изменят себя» (13:11)"
            )
            kb = build_habits_keyboard(today)
            await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML", reply_markup=kb)

        # AI personalized reflection if score < 70
        if score < 70:
            missed_list = ", ".join(h["name"] for h in missed[:6])
            prompt = (
                f"Сегодня я выполнил {score:.0f}% своих привычек. "
                f"Пропустил: {missed_list}. "
                f"Дай мне короткое (3-4 предложения) честное наставление — "
                f"психологическое и исламское. Без воды."
            )
            reflection = await ai_chat(OWNER_CHAT_ID, prompt)
            await bot.send_message(OWNER_CHAT_ID, f"💬 <i>{reflection}</i>", parse_mode="HTML")

    except Exception as e:
        log.error(f"Evening check failed: {e}")


async def weekly_report(bot: Bot):
    """Runs every Sunday at 20:00 — weekly summary and analysis."""
    if not OWNER_CHAT_ID:
        return
    try:
        from web.database import get_scores_range, get_streak, get_books, get_learning
        scores = get_scores_range(7)
        streak = get_streak()
        books = get_books()
        skills = get_learning()

        avg = sum(d["score"] for d in scores) / len(scores) if scores else 0
        best_day = max(scores, key=lambda d: d["score"]) if scores else None
        worst_day = min(scores, key=lambda d: d["score"]) if scores else None
        days_above_70 = sum(1 for d in scores if d["score"] >= 70)

        reading = [b for b in books if b["status"] == "reading"]
        finished_books = [b for b in books if b["status"] == "finished"]

        emoji = "🟢" if avg >= 70 else "🟡" if avg >= 50 else "🔴"

        lines = [
            f"📅 <b>Итоги недели</b> — {date.today().strftime('%d.%m.%Y')}",
            "",
            f"{emoji} Средний score: <b>{avg:.0f}%</b>",
            f"🔥 Streak: <b>{streak} дней</b>",
            f"✅ Дней с выполнением ≥70%: <b>{days_above_70}/7</b>",
        ]
        if best_day:
            lines.append(f"🏆 Лучший день: {best_day['date']} ({best_day['score']:.0f}%)")
        if worst_day:
            lines.append(f"⚠️ Худший день: {worst_day['date']} ({worst_day['score']:.0f}%)")

        lines += ["", "<b>📚 Книги:</b>"]
        if reading:
            for b in reading:
                pct = int(b["current_page"] / b["total_pages"] * 100) if b["total_pages"] else 0
                lines.append(f"  📖 {b['title']} — {pct}%")
        else:
            lines.append("  Нет активных книг")
        lines.append(f"  Прочитано всего: {len(finished_books)} книг")

        lines += ["", "<b>🧠 Навыки:</b>"]
        if skills:
            for s in skills:
                pct = int(s["hours_total"] / s["target_hours"] * 100) if s["target_hours"] else 0
                lines.append(f"  {s['skill']}: {s['hours_total']:.1f}ч ({pct}%)")
        else:
            lines.append("  Навыки не добавлены")

        msg = "\n".join(lines)
        await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML")

        # AI weekly analysis
        week_summary = f"За последние 7 дней мой средний score привычек — {avg:.0f}%. Лучший день — {best_day['score']:.0f}%, худший — {worst_day['score']:.0f}%. Выполнял ≥70% в {days_above_70} из 7 дней."
        prompt = (
            f"{week_summary} "
            f"Дай мне честный анализ недели (3-5 предложений) и 1 конкретную цель на следующую неделю. "
            f"Исламский и психологический подход. Кратко."
        )
        analysis = await ai_chat(OWNER_CHAT_ID, prompt)
        await bot.send_message(OWNER_CHAT_ID, f"🤖 <i>{analysis}</i>", parse_mode="HTML")

    except Exception as e:
        log.error(f"Weekly report failed: {e}")


async def streak_guard(bot: Bot):
    """Runs at 22:30 — warns if streak about to break (score still low)."""
    if not OWNER_CHAT_ID:
        return
    try:
        from web.database import get_daily_score, get_streak
        today = date.today().isoformat()
        score = get_daily_score(today)
        streak = get_streak()

        if score < 50 and streak >= 3:
            from bot.handlers.habits_inline import build_habits_keyboard
            msg = (
                f"⚡ <b>ВНИМАНИЕ! Streak под угрозой!</b>\n\n"
                f"🔥 Streak: <b>{streak} дней</b> — потеряешь если не выполнишь хотя бы 50%!\n"
                f"Сейчас: <b>{score:.0f}%</b>\n\n"
                f"30 минут — ещё можно спасти. Действуй:"
            )
            kb = build_habits_keyboard(today)
            await bot.send_message(OWNER_CHAT_ID, msg, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        log.error(f"Streak guard failed: {e}")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Asia/Almaty")  # UTC+6

    # Morning motivation + habit keyboard
    scheduler.add_job(morning_reminder, "cron", hour=7, minute=0, args=[bot])

    # Mid-day nudge if score < 40%
    scheduler.add_job(midday_check, "cron", hour=13, minute=0, args=[bot])

    # Evening report + punishment
    scheduler.add_job(evening_check, "cron", hour=21, minute=0, args=[bot])

    # Streak guard — last chance at 22:30
    scheduler.add_job(streak_guard, "cron", hour=22, minute=30, args=[bot])

    # Weekly report — every Sunday at 20:00
    scheduler.add_job(weekly_report, "cron", day_of_week="sun", hour=20, minute=0, args=[bot])

    return scheduler

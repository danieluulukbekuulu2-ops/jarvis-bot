from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from datetime import date
import os

from web.database import (
    get_habits, get_habit_log, toggle_habit, get_daily_score,
    get_streak, get_scores_range, get_books, add_book, update_book,
    get_learning, add_learning, log_learning, save_mood, get_mood,
    get_health_profile,
)

app = FastAPI(title="Personal Tracker")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


# ── Habits ──

@app.get("/api/habits")
async def api_habits():
    return get_habits()


@app.get("/api/habits/log/{date_str}")
async def api_habit_log(date_str: str):
    return get_habit_log(date_str)


class ToggleHabit(BaseModel):
    habit_id: int
    date: str
    done: int


@app.post("/api/habits/toggle")
async def api_toggle(data: ToggleHabit):
    toggle_habit(data.habit_id, data.date, data.done)
    return {"ok": True, "score": get_daily_score(data.date)}


@app.get("/api/stats")
async def api_stats():
    today = date.today().isoformat()
    return {
        "today_score": round(get_daily_score(today), 1),
        "streak": get_streak(),
        "scores_30d": get_scores_range(30),
    }


# ── Books ──

@app.get("/api/books")
async def api_books():
    return get_books()


class AddBook(BaseModel):
    title: str
    author: str = ""
    total_pages: int = 0


@app.post("/api/books")
async def api_add_book(data: AddBook):
    add_book(data.title, data.author, data.total_pages)
    return {"ok": True}


class UpdateBook(BaseModel):
    book_id: int
    current_page: int
    status: str | None = None


@app.post("/api/books/update")
async def api_update_book(data: UpdateBook):
    update_book(data.book_id, data.current_page, data.status)
    return {"ok": True}


# ── Learning ──

@app.get("/api/learning")
async def api_learning():
    return get_learning()


class AddLearning(BaseModel):
    skill: str
    category: str = ""
    target_hours: float = 100


@app.post("/api/learning")
async def api_add_learning(data: AddLearning):
    add_learning(data.skill, data.category, data.target_hours)
    return {"ok": True}


class LogLearning(BaseModel):
    learning_id: int
    hours: float
    notes: str = ""


@app.post("/api/learning/log")
async def api_log_learning(data: LogLearning):
    log_learning(data.learning_id, data.hours, data.notes)
    return {"ok": True}


# ── Mood ──

@app.get("/api/mood/{date_str}")
async def api_get_mood(date_str: str):
    return get_mood(date_str) or {}


class SaveMood(BaseModel):
    date: str
    mood: int
    energy: int
    gratitude: str = ""
    notes: str = ""


@app.post("/api/mood")
async def api_save_mood(data: SaveMood):
    save_mood(data.date, data.mood, data.energy, data.gratitude, data.notes)
    return {"ok": True}


# ── Workout of the Day (AI) ──

import json
from openai import AsyncOpenAI
from bot.config import OPENAI_API_KEY
from datetime import datetime

_openai = AsyncOpenAI(api_key=OPENAI_API_KEY)
_workout_cache: dict = {}  # date -> workout text


@app.get("/api/workout")
async def api_workout():
    today = date.today().isoformat()
    if today in _workout_cache:
        return {"workout": _workout_cache[today], "cached": True}

    profile = get_health_profile()
    day_num = (date.today() - date(2026, 1, 1)).days % 7  # cycle 0-6

    days = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
    day_name = days[datetime.today().weekday()]

    prompt = f"""Составь тренировку на сегодня ({day_name}).

Важные ограничения: {profile['injuries']}
Дополнительно: {profile['notes']}

Требования:
- Учти ограничения по ключице строго
- Укажи упражнения, подходы, повторения, время отдыха
- Разминка (5 мин) + основная часть (30-40 мин) + заминка (5 мин)
- Пиши чётко, по пунктам, без воды
- В конце напиши мотивирующую строку (1 предложение) со ссылкой на ислам или психологию"""

    resp = await _openai.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
    )
    workout = resp.choices[0].message.content
    _workout_cache[today] = workout
    return {"workout": workout, "cached": False}

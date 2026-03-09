"""Database layer — SQLite (local file, persistent)."""
import sqlite3
import os
from datetime import date, timedelta

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "tracker.db"))


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            icon TEXT DEFAULT '',
            sort_order INTEGER DEFAULT 0,
            active INTEGER DEFAULT 1,
            description TEXT DEFAULT '',
            tip TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS health_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            injuries TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS habit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            FOREIGN KEY (habit_id) REFERENCES habits(id),
            UNIQUE(habit_id, date)
        );
        CREATE TABLE IF NOT EXISTS mood_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,
            mood INTEGER DEFAULT 5,
            energy INTEGER DEFAULT 5,
            gratitude TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT DEFAULT '',
            total_pages INTEGER DEFAULT 0,
            current_page INTEGER DEFAULT 0,
            status TEXT DEFAULT 'reading',
            started_at TEXT DEFAULT '',
            finished_at TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS learning (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill TEXT NOT NULL,
            category TEXT DEFAULT '',
            hours_total REAL DEFAULT 0,
            target_hours REAL DEFAULT 100,
            status TEXT DEFAULT 'active'
        );
        CREATE TABLE IF NOT EXISTS learning_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            learning_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            hours REAL DEFAULT 0,
            notes TEXT DEFAULT '',
            FOREIGN KEY (learning_id) REFERENCES learning(id)
        );
    """)

    _exec_one(conn, """
        INSERT OR IGNORE INTO health_profile (id, injuries, notes)
        VALUES (1, 'Спица в ключице (правой)',
        'Нельзя нагружать правое плечо: жим штанги, тяга к подбородку, отжимания с широкой постановкой.')
    """)

    if conn.execute("SELECT COUNT(*) FROM habits").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO habits (name, category, icon, sort_order) VALUES (?, ?, ?, ?)",
            [
                ("Намаз Фаджр",             "Дин",        "🕌", 1),
                ("Намаз Зухр",              "Дин",        "🕌", 2),
                ("Намаз Аср",               "Дин",        "🕌", 3),
                ("Намаз Магриб",            "Дин",        "🕌", 4),
                ("Намаз Иша",               "Дин",        "🕌", 5),
                ("Коран (мин. 1 страница)", "Дин",        "📖", 6),
                ("Утреннее дуа / зикр",     "Дин",        "🤲", 7),
                ("Вечернее дуа / зикр",     "Дин",        "🤲", 8),
                ("Тренировка",              "Здоровье",   "💪", 10),
                ("Правильное питание",      "Здоровье",   "🥗", 11),
                ("Сон 7-8 часов",           "Здоровье",   "😴", 12),
                ("Без телефона перед сном", "Здоровье",   "📵", 13),
                ("Холодная вода утром",     "Здоровье",   "🧊", 14),
                ("Вода 2 литра",            "Здоровье",   "💦", 15),
                ("8000+ шагов",             "Здоровье",   "🚶", 16),
                ("Растяжка 10 мин",         "Здоровье",   "🤸", 17),
                ("Читать 10+ страниц",      "Развитие",   "📚", 20),
                ("Учить навык 30 минут",    "Развитие",   "🧠", 21),
                ("Работать над проектом",   "Развитие",   "💻", 22),
                ("Дневник благодарности",   "Мышление",   "🙏", 30),
                ("Не жаловаться",           "Мышление",   "🤐", 31),
                ("Помочь кому-то",          "Мышление",   "🤝", 32),
                ("Холодный душ",            "Дисциплина", "🥶", 40),
                ("Встать до Фаджра",        "Дисциплина", "⏰", 41),
                ("Умывание (утро)",         "Кожа",       "🧴", 51),
                ("Умывание (вечер)",        "Кожа",       "🌙", 52),
                ("Увлажняющий крем",        "Кожа",       "💧", 53),
                ("SPF защита",              "Кожа",       "☀️", 54),
                ("Мьюинг (позиция языка)",  "Лукс",       "👄", 60),
                ("Осанка — ровная спина",   "Лукс",       "🧍", 61),
                ("Уход за волосами",        "Лукс",       "💈", 62),
                ("Без сахара",              "Лукс",       "🚫", 63),
                ("Жевательная нагрузка",    "Лукс",       "🦷", 64),
            ],
        )

    conn.commit()
    conn.close()


def _exec_one(conn, sql, params=()):
    conn.execute(sql, params)


# ── Health profile ──

def get_health_profile() -> dict:
    conn = get_db()
    row = conn.execute("SELECT * FROM health_profile WHERE id=1").fetchone()
    conn.close()
    return dict(row) if row else {"injuries": "", "notes": ""}


# ── Habits ──

def get_habits():
    conn = get_db()
    rows = conn.execute("SELECT * FROM habits WHERE active=1 ORDER BY sort_order").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_habit_log(date_str: str):
    conn = get_db()
    rows = conn.execute("SELECT * FROM habit_log WHERE date=?", (date_str,)).fetchall()
    conn.close()
    return {r["habit_id"]: r["done"] for r in rows}


def toggle_habit(habit_id: int, date_str: str, done: int):
    conn = get_db()
    conn.execute("""
        INSERT INTO habit_log (habit_id, date, done) VALUES (?, ?, ?)
        ON CONFLICT(habit_id, date) DO UPDATE SET done=?
    """, (habit_id, date_str, done, done))
    conn.commit()
    conn.close()


def get_daily_score(date_str: str) -> float:
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM habits WHERE active=1").fetchone()[0]
    done  = conn.execute("SELECT COUNT(*) FROM habit_log WHERE date=? AND done=1", (date_str,)).fetchone()[0]
    conn.close()
    return (done / total * 100) if total > 0 else 0


def get_streak() -> int:
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM habits WHERE active=1").fetchone()[0]
    if total == 0:
        conn.close()
        return 0
    d = date.today()
    streak = 0
    while True:
        ds = d.isoformat()
        done = conn.execute("SELECT COUNT(*) FROM habit_log WHERE date=? AND done=1", (ds,)).fetchone()[0]
        if done / total >= 0.5:
            streak += 1
            d -= timedelta(days=1)
        else:
            break
    conn.close()
    return streak


def get_total_good_days() -> int:
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM habits WHERE active=1").fetchone()[0]
    if total == 0:
        conn.close()
        return 0
    half = total / 2.0
    rows = conn.execute("""
        SELECT date, COUNT(*) as cnt FROM habit_log
        WHERE done=1 GROUP BY date HAVING cnt >= ?
    """, (half,)).fetchall()
    conn.close()
    return len(rows)


def get_scores_range(days: int = 30) -> list[dict]:
    today = date.today()
    results = []
    for i in range(days - 1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        results.append({"date": d, "score": round(get_daily_score(d), 1)})
    return results


# ── Books ──

def get_books():
    conn = get_db()
    rows = conn.execute("SELECT * FROM books ORDER BY status, id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_book(title, author, total_pages):
    conn = get_db()
    conn.execute(
        "INSERT INTO books (title, author, total_pages, started_at) VALUES (?,?,?,?)",
        (title, author, total_pages, date.today().isoformat()),
    )
    conn.commit()
    conn.close()


def update_book(book_id, current_page, status=None):
    conn = get_db()
    if status == "finished":
        conn.execute(
            "UPDATE books SET current_page=?, status='finished', finished_at=? WHERE id=?",
            (current_page, date.today().isoformat(), book_id),
        )
    else:
        conn.execute("UPDATE books SET current_page=? WHERE id=?", (current_page, book_id))
    conn.commit()
    conn.close()


# ── Learning ──

def get_learning():
    conn = get_db()
    rows = conn.execute("SELECT * FROM learning WHERE status='active' ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_learning(skill, category, target_hours):
    conn = get_db()
    conn.execute(
        "INSERT INTO learning (skill, category, target_hours) VALUES (?,?,?)",
        (skill, category, target_hours),
    )
    conn.commit()
    conn.close()


def log_learning(learning_id, hours, notes, date_str=None):
    if not date_str:
        date_str = date.today().isoformat()
    conn = get_db()
    conn.execute(
        "INSERT INTO learning_log (learning_id, date, hours, notes) VALUES (?,?,?,?)",
        (learning_id, date_str, hours, notes),
    )
    conn.execute(
        "UPDATE learning SET hours_total = hours_total + ? WHERE id=?",
        (hours, learning_id),
    )
    conn.commit()
    conn.close()


# ── Mood ──

def save_mood(date_str, mood, energy, gratitude="", notes=""):
    conn = get_db()
    conn.execute("""
        INSERT INTO mood_log (date, mood, energy, gratitude, notes) VALUES (?,?,?,?,?)
        ON CONFLICT(date) DO UPDATE SET mood=?, energy=?, gratitude=?, notes=?
    """, (date_str, mood, energy, gratitude, notes, mood, energy, gratitude, notes))
    conn.commit()
    conn.close()


def get_mood(date_str):
    conn = get_db()
    row = conn.execute("SELECT * FROM mood_log WHERE date=?", (date_str,)).fetchone()
    conn.close()
    return dict(row) if row else None


init_db()

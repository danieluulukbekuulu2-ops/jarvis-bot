"""Database layer — PostgreSQL via psycopg2 (Neon.tech free tier)."""
import os
import psycopg2
import psycopg2.extras
from datetime import date, timedelta

DATABASE_URL = os.getenv("DATABASE_URL")


def get_db():
    conn = psycopg2.connect(DATABASE_URL)
    return conn


# ── Low-level helpers ─────────────────────────────────────────────────────────

def _fetchall(conn, sql, params=()):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]


def _fetchone(conn, sql, params=()):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None


def _scalar(conn, sql, params=()):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        return row[0] if row else 0


def _exec(conn, sql, params=()):
    with conn.cursor() as cur:
        cur.execute(sql, params)


def _execmany(conn, sql, rows):
    with conn.cursor() as cur:
        cur.executemany(sql, rows)


# ── Schema init ───────────────────────────────────────────────────────────────

def init_db():
    conn = get_db()

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS habits (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            icon TEXT DEFAULT '',
            sort_order INTEGER DEFAULT 0,
            active INTEGER DEFAULT 1,
            description TEXT DEFAULT '',
            tip TEXT DEFAULT ''
        )
    """)

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS health_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            injuries TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        )
    """)

    _exec(conn, """
        INSERT INTO health_profile (id, injuries, notes)
        VALUES (1,
            'Спица в ключице (правой)',
            'Нельзя нагружать правое плечо: жим штанги, тяга к подбородку, отжимания с широкой постановкой. Рекомендуется: упражнения на ноги, кор, кардио, лёгкие тяги нейтральным хватом.'
        )
        ON CONFLICT (id) DO NOTHING
    """)

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS habit_log (
            id SERIAL PRIMARY KEY,
            habit_id INTEGER NOT NULL REFERENCES habits(id),
            date TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            UNIQUE(habit_id, date)
        )
    """)

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS mood_log (
            id SERIAL PRIMARY KEY,
            date TEXT NOT NULL UNIQUE,
            mood INTEGER DEFAULT 5,
            energy INTEGER DEFAULT 5,
            gratitude TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        )
    """)

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS books (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT DEFAULT '',
            total_pages INTEGER DEFAULT 0,
            current_page INTEGER DEFAULT 0,
            status TEXT DEFAULT 'reading',
            started_at TEXT DEFAULT '',
            finished_at TEXT DEFAULT ''
        )
    """)

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS learning (
            id SERIAL PRIMARY KEY,
            skill TEXT NOT NULL,
            category TEXT DEFAULT '',
            hours_total REAL DEFAULT 0,
            target_hours REAL DEFAULT 100,
            status TEXT DEFAULT 'active'
        )
    """)

    _exec(conn, """
        CREATE TABLE IF NOT EXISTS learning_log (
            id SERIAL PRIMARY KEY,
            learning_id INTEGER NOT NULL REFERENCES learning(id),
            date TEXT NOT NULL,
            hours REAL DEFAULT 0,
            notes TEXT DEFAULT ''
        )
    """)

    # Seed default habits if table is empty
    count = _scalar(conn, "SELECT COUNT(*) FROM habits")
    if count == 0:
        defaults = [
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
        ]
        _execmany(conn,
            "INSERT INTO habits (name, category, icon, sort_order) VALUES (%s, %s, %s, %s)",
            defaults,
        )

    conn.commit()
    conn.close()


# ── Health profile ────────────────────────────────────────────────────────────

def get_health_profile() -> dict:
    conn = get_db()
    row = _fetchone(conn, "SELECT * FROM health_profile WHERE id=1")
    conn.close()
    return row or {"injuries": "", "notes": ""}


# ── Habits ────────────────────────────────────────────────────────────────────

def get_habits():
    conn = get_db()
    rows = _fetchall(conn, "SELECT * FROM habits WHERE active=1 ORDER BY sort_order")
    conn.close()
    return rows


def get_habit_log(date_str: str):
    conn = get_db()
    rows = _fetchall(conn, "SELECT * FROM habit_log WHERE date=%s", (date_str,))
    conn.close()
    return {r["habit_id"]: r["done"] for r in rows}


def toggle_habit(habit_id: int, date_str: str, done: int):
    conn = get_db()
    _exec(conn, """
        INSERT INTO habit_log (habit_id, date, done) VALUES (%s, %s, %s)
        ON CONFLICT (habit_id, date) DO UPDATE SET done = EXCLUDED.done
    """, (habit_id, date_str, done))
    conn.commit()
    conn.close()


def get_daily_score(date_str: str) -> float:
    conn = get_db()
    total = _scalar(conn, "SELECT COUNT(*) FROM habits WHERE active=1")
    done  = _scalar(conn, "SELECT COUNT(*) FROM habit_log WHERE date=%s AND done=1", (date_str,))
    conn.close()
    return (done / total * 100) if total > 0 else 0


def get_streak() -> int:
    conn = get_db()
    total = _scalar(conn, "SELECT COUNT(*) FROM habits WHERE active=1")
    if total == 0:
        conn.close()
        return 0
    d = date.today()
    streak = 0
    while True:
        ds = d.isoformat()
        done = _scalar(conn, "SELECT COUNT(*) FROM habit_log WHERE date=%s AND done=1", (ds,))
        if done / total >= 0.5:
            streak += 1
            d -= timedelta(days=1)
        else:
            break
    conn.close()
    return streak


def get_total_good_days() -> int:
    conn = get_db()
    total = _scalar(conn, "SELECT COUNT(*) FROM habits WHERE active=1")
    if total == 0:
        conn.close()
        return 0
    half = total / 2.0
    count = _scalar(conn, """
        SELECT COUNT(*) FROM (
            SELECT date FROM habit_log WHERE done=1
            GROUP BY date HAVING COUNT(*) >= %s
        ) sub
    """, (half,))
    conn.close()
    return count


def get_scores_range(days: int = 30) -> list[dict]:
    today = date.today()
    results = []
    for i in range(days - 1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        results.append({"date": d, "score": round(get_daily_score(d), 1)})
    return results


# ── Books ─────────────────────────────────────────────────────────────────────

def get_books():
    conn = get_db()
    rows = _fetchall(conn, "SELECT * FROM books ORDER BY status, id DESC")
    conn.close()
    return rows


def add_book(title, author, total_pages):
    conn = get_db()
    _exec(conn,
        "INSERT INTO books (title, author, total_pages, started_at) VALUES (%s, %s, %s, %s)",
        (title, author, total_pages, date.today().isoformat()),
    )
    conn.commit()
    conn.close()


def update_book(book_id, current_page, status=None):
    conn = get_db()
    if status == "finished":
        _exec(conn,
            "UPDATE books SET current_page=%s, status='finished', finished_at=%s WHERE id=%s",
            (current_page, date.today().isoformat(), book_id),
        )
    else:
        _exec(conn, "UPDATE books SET current_page=%s WHERE id=%s", (current_page, book_id))
    conn.commit()
    conn.close()


# ── Learning ──────────────────────────────────────────────────────────────────

def get_learning():
    conn = get_db()
    rows = _fetchall(conn, "SELECT * FROM learning WHERE status='active' ORDER BY id")
    conn.close()
    return rows


def add_learning(skill, category, target_hours):
    conn = get_db()
    _exec(conn,
        "INSERT INTO learning (skill, category, target_hours) VALUES (%s, %s, %s)",
        (skill, category, target_hours),
    )
    conn.commit()
    conn.close()


def log_learning(learning_id, hours, notes, date_str=None):
    if not date_str:
        date_str = date.today().isoformat()
    conn = get_db()
    _exec(conn,
        "INSERT INTO learning_log (learning_id, date, hours, notes) VALUES (%s, %s, %s, %s)",
        (learning_id, date_str, hours, notes),
    )
    _exec(conn,
        "UPDATE learning SET hours_total = hours_total + %s WHERE id=%s",
        (hours, learning_id),
    )
    conn.commit()
    conn.close()


# ── Mood ──────────────────────────────────────────────────────────────────────

def save_mood(date_str, mood, energy, gratitude="", notes=""):
    conn = get_db()
    _exec(conn, """
        INSERT INTO mood_log (date, mood, energy, gratitude, notes)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (date) DO UPDATE SET
            mood=EXCLUDED.mood, energy=EXCLUDED.energy,
            gratitude=EXCLUDED.gratitude, notes=EXCLUDED.notes
    """, (date_str, mood, energy, gratitude, notes))
    conn.commit()
    conn.close()


def get_mood(date_str):
    conn = get_db()
    row = _fetchone(conn, "SELECT * FROM mood_log WHERE date=%s", (date_str,))
    conn.close()
    return row


init_db()

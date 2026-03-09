import sqlite3
import os
from datetime import date, datetime

# On Railway: set DB_PATH=/data/tracker.db and mount a Volume at /data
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

        INSERT OR IGNORE INTO health_profile (id, injuries, notes)
        VALUES (1, 'Спица в ключице (правой)', 'Нельзя нагружать правое плечо: жим штанги, тяга к подбородку, отжимания с широкой постановкой. Рекомендуется: упражнения на ноги, кор, кардио, лёгкие тяги нейтральным хватом.');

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

        CREATE TABLE IF NOT EXISTS goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            target_date TEXT DEFAULT '',
            progress INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active'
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

        CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            week_start TEXT NOT NULL UNIQUE,
            wins TEXT DEFAULT '',
            lessons TEXT DEFAULT '',
            challenge TEXT DEFAULT '',
            islamic_reflection TEXT DEFAULT '',
            next_week_focus TEXT DEFAULT ''
        );
    """)

    # seed default habits if empty
    if conn.execute("SELECT COUNT(*) FROM habits").fetchone()[0] == 0:
        defaults = [
            ("Намаз Фаджр", "Дин", "🕌", 1),
            ("Намаз Зухр", "Дин", "🕌", 2),
            ("Намаз Аср", "Дин", "🕌", 3),
            ("Намаз Магриб", "Дин", "🕌", 4),
            ("Намаз Иша", "Дин", "🕌", 5),
            ("Коран (мин. 1 страница)", "Дин", "📖", 6),
            ("Утреннее дуа / зикр", "Дин", "🤲", 7),
            ("Вечернее дуа / зикр", "Дин", "🤲", 8),
            ("Тренировка", "Здоровье", "💪", 10),
            ("Правильное питание", "Здоровье", "🥗", 11),
            ("Сон 7-8 часов", "Здоровье", "😴", 12),
            ("Без телефона перед сном", "Здоровье", "📵", 13),
            ("Читать 10+ страниц", "Развитие", "📚", 20),
            ("Учить навык 30 минут", "Развитие", "🧠", 21),
            ("Работать над проектом", "Развитие", "💻", 22),
            ("Дневник благодарности", "Мышление", "🙏", 30),
            ("Не жаловаться", "Мышление", "🤐", 31),
            ("Помочь кому-то", "Мышление", "🤝", 32),
            ("Холодный душ", "Дисциплина", "🥶", 40),
            ("Встать до Фаджра", "Дисциплина", "⏰", 41),
        ]
        conn.executemany(
            "INSERT INTO habits (name, category, icon, sort_order) VALUES (?, ?, ?, ?)",
            defaults,
        )
    # add description/tip columns if missing (migration)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(habits)").fetchall()]
    if "description" not in cols:
        conn.execute("ALTER TABLE habits ADD COLUMN description TEXT DEFAULT ''")
    if "tip" not in cols:
        conn.execute("ALTER TABLE habits ADD COLUMN tip TEXT DEFAULT ''")

    # seed descriptions
    descriptions = {
        1:  ("Фаджр — намаз на рассвете. Пророк ﷺ сказал: «Кто совершит утренний намаз, тот находится под защитой Аллаха».",
              "Соверши вуду, встань лицом к кибле, прочитай 2 ракаата. Лучшее время — за 15-30 минут до восхода."),
        2:  ("Зухр — полуденный намаз. 4 ракаата. Совершается когда солнце минует зенит.",
              "Отложи телефон, сделай вуду. Используй это время как перезагрузку в середине дня."),
        3:  ("Аср — послеполуденный намаз. 4 ракаата. Пророк ﷺ особо указал на его важность.",
              "«Кто пропустит намаз Аср — как будто лишился семьи и имущества» (Бухари). Не пропускай."),
        4:  ("Магриб — намаз после заката. 3 ракаата. Совершается сразу после захода солнца.",
              "Лучшее время — в первые 5-10 минут после захода. Не откладывай."),
        5:  ("Иша — ночной намаз. 4 ракаата. Закрывает день перед Аллахом.",
              "После Иша желательно прочитать Витр (1-3 ракаата). Это завершает твой день духовно."),
        6:  ("Коран — прямое слово Аллаха. Регулярное чтение очищает сердце и наполняет смыслом.",
              "Начни с 1 страницы. Читай с таджвидом или хотя бы вдумчиво. Лучшее время — после Фаджра."),
        7:  ("Утренние азкары — защита и программирование дня. Занимают 5-10 минут.",
              "Аятуль Курси, 3 раза Сура Аль-Ихляс, Аль-Фаляк, Ан-Нас. Субханаллах 33, Альхамдулиллях 33, Аллаху Акбар 34."),
        8:  ("Вечерние азкары — благодарность за прожитый день и защита на ночь.",
              "Читай после Магриба или Иша. Те же азкары что утром + Астагфируллах 100 раз."),
        9:  ("Тренировка — инвестиция в твоё тело. Сила, выносливость, уверенность.",
              "⚠️ Учти: спица в ключице. Нажми кнопку 'Тренировка дня' для персонального плана с учётом травмы."),
        10: ("Правильное питание — топливо для мозга и тела. Пророк ﷺ ел умеренно: 1/3 еда, 1/3 вода, 1/3 воздух.",
              "Убери сахар, фастфуд, газировку. Добавь белок, овощи, воду. Завтрак — обязательно."),
        11: ("Сон 7-8 часов — во сне восстанавливается тело, закрепляется память, вырабатываются гормоны.",
              "Ложись до 23:00. Темнота, прохлада, без телефона за час до сна. Вставай в одно время."),
        12: ("Телефон перед сном — синий свет блокирует мелатонин, мозг не отдыхает, ты просыпаешься разбитым.",
              "Замени телефон на книгу, азкары или просто тишину. Хотя бы 30 минут без экрана."),
        13: ("Чтение 10 страниц — за год это 10-15 книг. Знания = сила и преимущество перед другими.",
              "Читай то что меняет мышление: биографии, психология, бизнес, религия. Не только соцсети."),
        14: ("30 минут обучения навыку — правило 10,000 часов Малькольма Гладуэлла. Ежедневная практика.",
              "Выбери 1-2 навыка и занимайся только ими. Python, английский, ораторство — что даст результат через год."),
        15: ("Работа над проектом — строишь что-то своё. Это путь к свободе и независимости.",
              "Хотя бы 1 задача в день. Прогресс > перфекционизм. Запусти несовершенное, улучшай потом."),
        16: ("Дневник благодарности — перепрограммирует мозг с негатива на позитив. Научно доказано.",
              "Запиши 3 конкретные вещи за которые благодарен. Не абстрактно — конкретно: кому, за что."),
        17: ("Не жаловаться — жалобы усиливают негатив и отталкивают людей. Сабр (терпение) — качество верующего.",
              "Поймал себя на жалобе — останови и скажи «Альхамдулиллях». Замени жалобу на решение."),
        18: ("Помочь кому-то — «Лучший из людей тот, кто приносит пользу людям» (Пророк ﷺ).",
              "Не обязательно большое. Дверь открыть, улыбнуться, помочь с вопросом. Малое постоянное."),
        19: ("Холодный душ — тренировка воли, выброс эндорфинов, бодрость на весь день.",
              "Начни с 30 секунд холодной воды в конце. Дыши глубоко. Через неделю будешь ждать этого."),
        20: ("Встать до Фаджра — время Тахаджуд. Самое ценное время для дуа и работы над собой.",
              "Поставь будильник на 30-40 минут до Фаджра. 2 ракаата Тахаджуд + личное дуа. Аллах отвечает в это время."),
    }
    for habit_id, (desc, tip) in descriptions.items():
        conn.execute("UPDATE habits SET description=?, tip=? WHERE id=?", (desc, tip, habit_id))

    # Migration: add health/hydration habits
    if conn.execute("SELECT COUNT(*) FROM habits WHERE name='Вода 2 литра'").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO habits (name, category, icon, sort_order) VALUES (?, ?, ?, ?)",
            [
                ("Холодная вода утром (500мл)", "Здоровье", "🧊", 14),
                ("Вода 2 литра", "Здоровье", "💦", 15),
                ("8000+ шагов", "Здоровье", "🚶", 16),
                ("Растяжка 10 мин", "Здоровье", "🤸", 17),
            ],
        )
        for name, desc, tip in [
            ("Холодная вода утром (500мл)",
             "500мл холодной воды натощак запускает метаболизм, промывает органы, улучшает кожу и энергию. Тело обезвожено после сна — вода до кофе/еды критична.",
             "Держи бутылку у кровати. Выпей сразу как встал — до умывания. Холодная = заряд бодрости. Можно добавить лимон."),
            ("Вода 2 литра",
             "60% тела — вода. Дефицит = усталость, головные боли, прыщи, сухая кожа, плохая концентрация. 2 литра — минимум, при тренировках больше.",
             "Носи бутылку везде. 8 стаканов в день. Пей до жажды, не после. Чай/кофе не считаются."),
            ("8000+ шагов",
             "8000 шагов в день снижает риск болезней сердца на 51%, улучшает настроение, сжигает жир, улучшает сон. Не нужен зал — просто ходи.",
             "Samsung Health или Apple Health. Паркуйся дальше, ходи пешком. 8000 шагов = ~6 км = ~1 час ходьбы суммарно за день."),
            ("Растяжка 10 мин",
             "Растяжка улучшает осанку, снижает боль в спине, увеличивает подвижность суставов. Критично если сидишь за компьютером.",
             "Утром или вечером. Шея, плечи, грудь, поясница, бёдра. Держи каждую позу 30 сек. YouTube: 'утренняя растяжка 10 минут'."),
        ]:
            conn.execute("UPDATE habits SET description=?, tip=? WHERE name=?", (desc, tip, name))

    # Migration: add looksmaxxing habits
    if conn.execute("SELECT COUNT(*) FROM habits WHERE category='Лукс'").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO habits (name, category, icon, sort_order) VALUES (?, ?, ?, ?)",
            [
                ("Мьюинг (позиция языка)", "Лукс", "👄", 60),
                ("Осанка — ровная спина",  "Лукс", "🧍", 61),
                ("Уход за волосами",       "Лукс", "💈", 62),
                ("Без сахара",             "Лукс", "🚫", 63),
                ("Жевательная нагрузка",   "Лукс", "🦷", 64),
            ],
        )
        for name, desc, tip in [
            ("Мьюинг (позиция языка)",
             "Мьюинг — правильная позиция языка: весь язык прижат к нёбу, зубы слегка сомкнуты, дышишь носом. При постоянной практике улучшает скулы, подбородок, форму лица.",
             "Это не упражнение, а постоянная привычка. Язык должен лежать НА нёбе весь день. Отмечай как выполнено если осознанно держал позицию целый день."),
            ("Осанка — ровная спина",
             "Прямая спина = уверенность, рост кажется больше, плечи шире. Плохая осанка = боль в шее/спине, скованность, слабое первое впечатление.",
             "Представь нитку из макушки тянущую вверх. Плечи назад и вниз. Ставь напоминание каждые 30 минут. Приложение: Posture Reminder."),
            ("Уход за волосами",
             "Здоровые волосы = важная часть внешности. Жирная голова, перхоть, ломкость — признаки неправильного ухода или дефицитов (биотин, цинк, железо).",
             "Мой 2-3 раза в неделю. Шампунь — на кожу головы, кондиционер — на длину. Не три полотенцем — промокай. Расчёсывай на влажных — широкими зубьями."),
            ("Без сахара",
             "Сахар — главный враг внешности: акне, воспаления, гликация (разрушает коллаген = морщины), лишний вес. Убрать сахар = улучшить кожу за 2-4 недели.",
             "Убери: газировку, сладости, сок из пакетов. Замени: фрукты, тёмный шоколад 70%+, орехи. Начни с газировки — это даст 80% результата."),
            ("Жевательная нагрузка",
             "Жевательные мышцы (массетеры) тренируются как любые. Развитые массетеры = квадратная мужественная нижняя часть лица, выраженная челюсть.",
             "Жевательная резинка Falim (твёрдая, без сахара) — 20-30 минут в день. Или твёрдая еда: морковь, яблоки. Нет боли в суставах — значит норм."),
        ]:
            conn.execute("UPDATE habits SET description=?, tip=? WHERE name=?", (desc, tip, name))

    # Migration: add skin care habits if not present
    if conn.execute("SELECT COUNT(*) FROM habits WHERE category='Кожа'").fetchone()[0] == 0:
        skin_defaults = [
            ("Умывание (утро)", "Кожа", "🧴", 51),
            ("Умывание (вечер)", "Кожа", "🌙", 52),
            ("Увлажняющий крем", "Кожа", "💧", 53),
            ("SPF защита", "Кожа", "☀️", 54),
        ]
        conn.executemany(
            "INSERT INTO habits (name, category, icon, sort_order) VALUES (?, ?, ?, ?)",
            skin_defaults,
        )

    skin_descs = {
        "Умывание (утро)": (
            "Утреннее умывание удаляет кожный жир, пот и бактерии, накопившиеся за ночь. Создаёт чистую основу для крема и SPF. Пропуск = поры забиваются, прыщи, тусклость.",
            "Вода комнатной температуры — не горячая. Мягкая пенка или гель без мыла. Массируй 30-40 секунд. Промокни (не три!) мягким полотенцем.",
        ),
        "Умывание (вечер)": (
            "Вечернее умывание — важнейший шаг. За день кожа накапливает пыль, пот, кожный жир и SPF. Всё это нужно смыть перед сном — иначе кожа не восстанавливается ночью.",
            "Двойное очищение если есть SPF: сначала масло/мицеллярная вода, потом пенка. Или просто мягкая пенка 60 секунд. Массируй подушечками пальцев — не три.",
        ),
        "Увлажняющий крем": (
            "Увлажнение — основа здоровой кожи. Без него кожа вырабатывает больше жира (компенсируя сухость), появляются прыщи и ранние морщины. Подходит для любого типа кожи.",
            "Наноси на ещё влажную кожу (через 30 сек после умывания — влага запечатывается). Утром — лёгкий гель/флюид. Вечером — чуть плотнее. Немного, без втирания.",
        ),
        "SPF защита": (
            "SPF — продукт #1 против старения. 80% видимых изменений кожи (пятна, морщины, неровный тон) вызваны ультрафиолетом. Работает даже в пасмурную погоду и у окна.",
            "SPF 30-50, каждое утро — последний шаг после крема. Зимой тоже. На улице дольше 2 часов — обновить. Предотвращает пятна, морщины и рак кожи.",
        ),
    }
    for name, (desc, tip) in skin_descs.items():
        conn.execute(
            "UPDATE habits SET description=?, tip=? WHERE name=? AND (description='' OR description IS NULL)",
            (desc, tip, name),
        )

    conn.commit()
    conn.close()


def get_total_good_days() -> int:
    """Total distinct days where score >= 50%."""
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


def get_health_profile() -> dict:
    conn = get_db()
    row = conn.execute("SELECT * FROM health_profile WHERE id=1").fetchone()
    conn.close()
    return dict(row) if row else {"injuries": "", "notes": ""}


# ── Query helpers ──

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
    done = conn.execute(
        "SELECT COUNT(*) FROM habit_log WHERE date=? AND done=1", (date_str,)
    ).fetchone()[0]
    conn.close()
    return (done / total * 100) if total > 0 else 0


def get_streak() -> int:
    """Count consecutive days with score >= 50%."""
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM habits WHERE active=1").fetchone()[0]
    if total == 0:
        conn.close()
        return 0

    d = date.today()
    streak = 0
    from datetime import timedelta
    while True:
        ds = d.isoformat()
        done = conn.execute(
            "SELECT COUNT(*) FROM habit_log WHERE date=? AND done=1", (ds,)
        ).fetchone()[0]
        if done / total >= 0.5:
            streak += 1
            d -= timedelta(days=1)
        else:
            break
    conn.close()
    return streak


def get_scores_range(days: int = 30) -> list[dict]:
    """Get daily scores for last N days."""
    from datetime import timedelta
    today = date.today()
    results = []
    for i in range(days - 1, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        score = get_daily_score(d)
        results.append({"date": d, "score": round(score, 1)})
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

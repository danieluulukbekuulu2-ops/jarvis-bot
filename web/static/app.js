const API = '';
let currentDate = new Date();
let habits = [];

// ── Level system ──
const LEVELS = [
    { min: 0,  max: 6,  name: "Новичок",       icon: "⭐" },
    { min: 7,  max: 20, name: "Практикующий",  icon: "⭐⭐" },
    { min: 21, max: 40, name: "Стойкий",        icon: "⭐⭐⭐" },
    { min: 41, max: 66, name: "Воин",           icon: "🏆" },
    { min: 67, max: Infinity, name: "Легенда",  icon: "👑" },
];
function getLevel(streak) {
    return LEVELS.find(l => streak >= l.min && streak <= l.max) || LEVELS[0];
}

// Category accent colors
const CAT_COLORS = {
    "Дин":       "#fbbf24",
    "Здоровье":  "#4ade80",
    "Развитие":  "#60a5fa",
    "Мышление":  "#c084fc",
    "Дисциплина":"#fb923c",
    "Кожа":      "#f472b6",
    "Лукс":      "#2dd4bf",
};

// ── Navigation ──
document.querySelectorAll('.nav-links a').forEach(link => {
    link.addEventListener('click', e => {
        e.preventDefault();
        document.querySelectorAll('.nav-links a').forEach(l => l.classList.remove('active'));
        link.classList.add('active');
        const tab = link.dataset.tab;
        document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
        document.getElementById('tab-' + tab).classList.add('active');
        if (tab === 'dashboard') loadDashboard();
        if (tab === 'habits') loadHabits();
        if (tab === 'books') loadBooks();
        if (tab === 'learning') loadLearning();
        if (tab === 'mood') loadMood();
        if (tab === 'guide') loadGuide();
    });
});

// ── Helpers ──
function dateStr(d) { return d.toISOString().split('T')[0]; }
function formatDate(d) {
    return d.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
}
async function api(path, opts) {
    const res = await fetch(API + path, opts);
    return res.json();
}
async function post(path, data) {
    return api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
}

// ── Dashboard ──
async function loadDashboard() {
    document.getElementById('today-date').textContent = formatDate(new Date());
    document.getElementById('cat-date-label').textContent = new Date().toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' });

    const [stats, books, learning] = await Promise.all([
        api('/api/stats'), api('/api/books'), api('/api/learning')
    ]);

    // Score ring
    const score = stats.today_score;
    const circ = 2 * Math.PI * 50; // 314.16
    const filled = (score / 100) * circ;
    const ring = document.getElementById('ring-fill');
    ring.setAttribute('stroke-dasharray', `${filled.toFixed(1)} ${(circ - filled).toFixed(1)}`);
    // Color by score
    ring.style.stroke = score >= 70 ? '#4ade80' : score >= 40 ? '#fbbf24' : '#f87171';
    document.getElementById('stat-score').textContent = score + '%';

    // Streak + level
    const streak = stats.streak;
    document.getElementById('stat-streak').textContent = streak;
    const lvl = getLevel(streak);
    document.getElementById('level-badge').textContent = `${lvl.icon} ${lvl.name} · Уровень ${LEVELS.indexOf(lvl) + 1}`;

    // XP bar: progress within current level
    const nextLvl = LEVELS[Math.min(LEVELS.indexOf(lvl) + 1, LEVELS.length - 1)];
    const xpCurrent = streak - lvl.min;
    const xpNeeded = lvl === nextLvl ? 1 : nextLvl.min - lvl.min;
    const xpPct = Math.min((xpCurrent / xpNeeded) * 100, 100);
    document.getElementById('xp-fill').style.width = xpPct + '%';
    const remaining = Math.max(nextLvl.min - streak, 0);
    document.getElementById('xp-label').textContent = remaining > 0
        ? `${remaining} дней до "${nextLvl.name}"`
        : 'Максимальный уровень!';

    // Week average
    const weekScores = stats.scores_30d.slice(-7);
    const weekAvg = weekScores.length ? Math.round(weekScores.reduce((s, d) => s + d.score, 0) / weekScores.length) : 0;
    document.getElementById('stat-week-avg').textContent = weekAvg + '%';

    document.getElementById('stat-books').textContent = books.filter(b => b.status === 'reading').length;
    document.getElementById('stat-skills').textContent = learning.length;

    drawChart(stats.scores_30d);
    await loadDashboardHabits();
    loadCategoryBreakdown();
}

async function loadCategoryBreakdown() {
    const today = dateStr(new Date());
    const [allHabits, log] = await Promise.all([api('/api/habits'), api('/api/habits/log/' + today)]);

    // Group by category
    const cats = {};
    allHabits.forEach(h => {
        if (!cats[h.category]) cats[h.category] = { total: 0, done: 0 };
        cats[h.category].total++;
        if (log[h.id] === 1) cats[h.category].done++;
    });

    const container = document.getElementById('category-breakdown');
    container.innerHTML = '';
    Object.entries(cats).forEach(([cat, data]) => {
        const pct = data.total > 0 ? Math.round(data.done / data.total * 100) : 0;
        const color = CAT_COLORS[cat] || '#888';
        const row = document.createElement('div');
        row.className = 'cat-row';
        row.innerHTML = `
            <div class="cat-name">${cat}</div>
            <div class="cat-bar-bg">
                <div class="cat-bar-fill" style="width:${pct}%;background:${color}"></div>
            </div>
            <div class="cat-pct" style="color:${color}">${pct}%</div>
            <div class="cat-count">${data.done}/${data.total}</div>
        `;
        container.appendChild(row);
    });
}

function drawChart(data) {
    const canvas = document.getElementById('chart-30d');
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = 200 * dpr;
    ctx.scale(dpr, dpr);
    const W = rect.width, H = 200;
    ctx.clearRect(0, 0, W, H);

    const pad = { top: 20, right: 10, bottom: 30, left: 40 };
    const cw = W - pad.left - pad.right;
    const ch = H - pad.top - pad.bottom;

    // grid
    ctx.strokeStyle = '#252535';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
        const y = pad.top + ch - (ch * i / 4);
        ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(W - pad.right, y); ctx.stroke();
        ctx.fillStyle = '#9898b0'; ctx.font = '11px Inter'; ctx.textAlign = 'right';
        ctx.fillText((i * 25) + '%', pad.left - 6, y + 4);
    }

    if (data.length < 2) return;

    // line
    const gradient = ctx.createLinearGradient(0, pad.top, 0, H - pad.bottom);
    gradient.addColorStop(0, '#4ade80');
    gradient.addColorStop(1, '#60a5fa');

    ctx.beginPath();
    ctx.strokeStyle = gradient;
    ctx.lineWidth = 3;
    ctx.lineJoin = 'round';
    data.forEach((d, i) => {
        const x = pad.left + (cw * i / (data.length - 1));
        const y = pad.top + ch - (ch * d.score / 100);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // fill area
    const last = data.length - 1;
    ctx.lineTo(pad.left + cw, pad.top + ch);
    ctx.lineTo(pad.left, pad.top + ch);
    ctx.closePath();
    const fillGrad = ctx.createLinearGradient(0, pad.top, 0, H - pad.bottom);
    fillGrad.addColorStop(0, 'rgba(74, 222, 128, 0.2)');
    fillGrad.addColorStop(1, 'rgba(96, 165, 250, 0)');
    ctx.fillStyle = fillGrad;
    ctx.fill();

    // dots
    data.forEach((d, i) => {
        const x = pad.left + (cw * i / (data.length - 1));
        const y = pad.top + ch - (ch * d.score / 100);
        ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2);
        ctx.fillStyle = d.score >= 70 ? '#4ade80' : d.score >= 40 ? '#fbbf24' : '#f87171';
        ctx.fill();
    });

    // x labels (every 5 days)
    ctx.fillStyle = '#9898b0'; ctx.font = '10px Inter'; ctx.textAlign = 'center';
    data.forEach((d, i) => {
        if (i % 5 === 0 || i === last) {
            const x = pad.left + (cw * i / (data.length - 1));
            ctx.fillText(d.date.slice(5), x, H - 8);
        }
    });
}

async function loadDashboardHabits() {
    habits = await api('/api/habits');
    const log = await api('/api/habits/log/' + dateStr(new Date()));
    const container = document.getElementById('dashboard-habits');
    container.innerHTML = '';

    habits.forEach(h => {
        const done = log[h.id] === 1;
        const div = document.createElement('div');
        div.className = 'habit-item' + (done ? ' done' : '');
        div.innerHTML = `
            <div class="habit-check">${done ? '✓' : ''}</div>
            <span class="habit-icon">${h.icon}</span>
            <span class="habit-name">${h.name}</span>
            <span class="habit-cat">${h.category}</span>
        `;
        div.onclick = async () => {
            const newDone = done ? 0 : 1;
            await post('/api/habits/toggle', { habit_id: h.id, date: dateStr(new Date()), done: newDone });
            loadDashboard();
        };
        container.appendChild(div);
    });
}

// ── Habits Tab ──
document.getElementById('prev-day').onclick = () => { currentDate.setDate(currentDate.getDate() - 1); loadHabits(); };
document.getElementById('next-day').onclick = () => { currentDate.setDate(currentDate.getDate() + 1); loadHabits(); };

async function loadHabits() {
    document.getElementById('habits-date').textContent = formatDate(currentDate);
    habits = await api('/api/habits');
    const ds = dateStr(currentDate);
    const log = await api('/api/habits/log/' + ds);

    const container = document.getElementById('habits-list');
    container.innerHTML = '';
    let doneCount = 0;

    habits.forEach(h => {
        const done = log[h.id] === 1;
        if (done) doneCount++;
        const div = document.createElement('div');
        div.className = 'habit-item' + (done ? ' done' : '');
        div.innerHTML = `
            <div class="habit-check">${done ? '✓' : ''}</div>
            <span class="habit-icon">${h.icon}</span>
            <span class="habit-name">${h.name}</span>
            <span class="habit-cat">${h.category}</span>
            <button class="habit-info-btn" title="Подробнее">ℹ</button>
        `;
        // toggle done on click (except info button)
        div.onclick = async (e) => {
            if (e.target.classList.contains('habit-info-btn')) return;
            const newDone = done ? 0 : 1;
            await post('/api/habits/toggle', { habit_id: h.id, date: ds, done: newDone });
            loadHabits();
        };
        // info button
        div.querySelector('.habit-info-btn').onclick = (e) => {
            e.stopPropagation();
            showHabitModal(h);
        };
        container.appendChild(div);
    });

    const pct = habits.length > 0 ? Math.round(doneCount / habits.length * 100) : 0;
    document.getElementById('score-bar-fill').style.width = pct + '%';
    document.getElementById('score-text').textContent = pct + '%';
}

// ── Books ──
function showAddBook() { document.getElementById('add-book-form').classList.remove('hidden'); }
function hideAddBook() { document.getElementById('add-book-form').classList.add('hidden'); }

async function addBook() {
    const title = document.getElementById('book-title').value.trim();
    if (!title) return;
    await post('/api/books', {
        title,
        author: document.getElementById('book-author').value.trim(),
        total_pages: parseInt(document.getElementById('book-pages').value) || 0
    });
    document.getElementById('book-title').value = '';
    document.getElementById('book-author').value = '';
    document.getElementById('book-pages').value = '';
    hideAddBook();
    loadBooks();
}

async function loadBooks() {
    const books = await api('/api/books');
    const container = document.getElementById('books-list');
    container.innerHTML = '';

    books.forEach(b => {
        const pct = b.total_pages > 0 ? Math.round(b.current_page / b.total_pages * 100) : 0;
        const div = document.createElement('div');
        div.className = 'book-card';
        div.innerHTML = `
            <div class="book-title">${b.title} <span class="book-status ${b.status}">${b.status === 'reading' ? 'Читаю' : 'Прочитано'}</span></div>
            <div class="book-author">${b.author || 'Автор неизвестен'}</div>
            <div class="book-progress">
                <div class="book-progress-bar"><div class="book-progress-fill" style="width:${pct}%"></div></div>
                <div class="book-pages"><span>${b.current_page}/${b.total_pages} стр.</span><span>${pct}%</span></div>
            </div>
            ${b.status === 'reading' ? `
            <div class="book-update">
                <input type="number" class="input" placeholder="Страница" id="book-page-${b.id}" value="${b.current_page}">
                <button class="btn-primary" onclick="updateBookPage(${b.id})">Обновить</button>
                <button class="btn-secondary" onclick="finishBook(${b.id}, ${b.total_pages})">Дочитал</button>
            </div>` : `<div style="font-size:12px;color:var(--text2);margin-top:8px">Прочитано: ${b.finished_at}</div>`}
        `;
        container.appendChild(div);
    });
}

async function updateBookPage(id) {
    const page = parseInt(document.getElementById('book-page-' + id).value) || 0;
    await post('/api/books/update', { book_id: id, current_page: page });
    loadBooks();
}

async function finishBook(id, totalPages) {
    await post('/api/books/update', { book_id: id, current_page: totalPages, status: 'finished' });
    loadBooks();
}

// ── Learning ──
function showAddSkill() { document.getElementById('add-skill-form').classList.remove('hidden'); }
function hideAddSkill() { document.getElementById('add-skill-form').classList.add('hidden'); }

async function addSkill() {
    const skill = document.getElementById('skill-name').value.trim();
    if (!skill) return;
    await post('/api/learning', {
        skill,
        category: document.getElementById('skill-category').value.trim(),
        target_hours: parseFloat(document.getElementById('skill-target').value) || 100
    });
    document.getElementById('skill-name').value = '';
    document.getElementById('skill-category').value = '';
    document.getElementById('skill-target').value = '';
    hideAddSkill();
    loadLearning();
}

async function loadLearning() {
    const skills = await api('/api/learning');
    const container = document.getElementById('learning-list');
    container.innerHTML = '';

    skills.forEach(s => {
        const pct = s.target_hours > 0 ? Math.round(s.hours_total / s.target_hours * 100) : 0;
        const div = document.createElement('div');
        div.className = 'skill-card';
        div.innerHTML = `
            <div class="skill-name">${s.skill}</div>
            <div class="skill-cat">${s.category || 'Общее'}</div>
            <div><span class="skill-hours">${s.hours_total.toFixed(1)}ч</span> <span class="skill-target">/ ${s.target_hours}ч цель (${pct}%)</span></div>
            <div class="skill-progress-bar"><div class="skill-progress-fill" style="width:${Math.min(pct, 100)}%"></div></div>
            <div class="skill-log">
                <input type="number" step="0.5" class="input" placeholder="Часы" id="skill-hours-${s.id}" style="width:80px">
                <input type="text" class="input" placeholder="Заметки" id="skill-notes-${s.id}" style="flex:1">
                <button class="btn-primary" onclick="logSkill(${s.id})">Добавить</button>
            </div>
        `;
        container.appendChild(div);
    });
}

async function logSkill(id) {
    const hours = parseFloat(document.getElementById('skill-hours-' + id).value) || 0;
    const notes = document.getElementById('skill-notes-' + id).value;
    if (hours <= 0) return;
    await post('/api/learning/log', { learning_id: id, hours, notes });
    document.getElementById('skill-hours-' + id).value = '';
    document.getElementById('skill-notes-' + id).value = '';
    loadLearning();
}

// ── Mood ──
document.getElementById('mood-slider').oninput = e => {
    document.getElementById('mood-value').textContent = e.target.value;
};
document.getElementById('energy-slider').oninput = e => {
    document.getElementById('energy-value').textContent = e.target.value;
};

async function loadMood() {
    const ds = dateStr(new Date());
    document.getElementById('mood-date-label').textContent = formatDate(new Date());
    const mood = await api('/api/mood/' + ds);
    if (mood && mood.mood) {
        document.getElementById('mood-slider').value = mood.mood;
        document.getElementById('mood-value').textContent = mood.mood;
        document.getElementById('energy-slider').value = mood.energy;
        document.getElementById('energy-value').textContent = mood.energy;
        document.getElementById('mood-gratitude').value = mood.gratitude || '';
        document.getElementById('mood-notes').value = mood.notes || '';
    }
}

async function saveMood() {
    await post('/api/mood', {
        date: dateStr(new Date()),
        mood: parseInt(document.getElementById('mood-slider').value),
        energy: parseInt(document.getElementById('energy-slider').value),
        gratitude: document.getElementById('mood-gratitude').value,
        notes: document.getElementById('mood-notes').value,
    });
    alert('Сохранено!');
}

// ── Habit Modal ──
const WORKOUT_HABIT_NAMES = ['тренировка', 'workout'];

async function showHabitModal(habit) {
    document.getElementById('modal-icon').textContent  = habit.icon || '✅';
    document.getElementById('modal-title').textContent = habit.name;
    document.getElementById('modal-desc').textContent  = habit.description || 'Описание скоро появится.';
    document.getElementById('modal-tip').textContent   = habit.tip || '';

    const workoutBlock = document.getElementById('modal-workout');
    const isWorkout = WORKOUT_HABIT_NAMES.some(w => habit.name.toLowerCase().includes(w));

    if (isWorkout) {
        workoutBlock.classList.remove('hidden');
        document.getElementById('workout-text').textContent = '⏳ Загружаю персональный план тренировки...';
        document.getElementById('habit-modal').classList.remove('hidden');
        try {
            const res = await api('/api/workout');
            document.getElementById('workout-text').textContent = res.workout;
        } catch {
            document.getElementById('workout-text').textContent = 'Ошибка загрузки. Проверь соединение.';
        }
    } else {
        workoutBlock.classList.add('hidden');
        document.getElementById('habit-modal').classList.remove('hidden');
    }
}

function closeHabitModal() {
    document.getElementById('habit-modal').classList.add('hidden');
}

function closeModal(e) {
    if (e.target.id === 'habit-modal') closeHabitModal();
}

document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeHabitModal();
});

// ── Guide ──
const GUIDE_DATA = [
  {
    cat: "Дин", catClass: "cat-deen",
    items: [
      {
        icon: "🕌", title: "Намаз — как совершать правильно",
        hadith: "«Намаз — это опора религии. Кто оставил его — разрушил религию» — Байхаки",
        steps: [
          "Сделай <b>вуду (омовение)</b>: намерение, Бисмиллях, вымой руки 3 раза, прополощи рот 3 раза, промой нос 3 раза, вымой лицо 3 раза, руки до локтей 3 раза (правая потом левая), протри голову 1 раз, вымой уши 1 раз, вымой ноги до щиколоток 3 раза.",
          "<b>Фаджр</b> — 2 ракаата (рассвет). Время: от начала рассвета до восхода солнца.",
          "<b>Зухр</b> — 4 ракаата (полдень). Время: от зенита до середины до Аср.",
          "<b>Аср</b> — 4 ракаата (послеполуденный). Не откладывай — до захода солнца.",
          "<b>Магриб</b> — 3 ракаата. Сразу после захода солнца, не откладывай.",
          "<b>Иша</b> — 4 ракаата. Лучшее время — до полуночи.",
          "<b>Каждый ракаат</b>: намерение → Аль-Фатиха + сура → поклон (руку) → подъём → земной поклон (саджда) → подъём → второй саджда.",
          "После 2-го и последнего ракаата — <b>ташаххуд</b> (сидя читаешь «Ат-тахийяту...»).",
          "Завершение: <b>«Ассаляму алейкум ва рахматуллах»</b> вправо и влево.",
        ],
        tip: "Скачай приложение Muslim Pro или Athan — покажет точное время намаза в твоём городе. Поставь будильники на все 5 намазов.",
      },
      {
        icon: "📖", title: "Коран — как читать каждый день",
        hadith: "«Лучший из вас тот, кто изучает Коран и обучает ему других» — Бухари",
        steps: [
          "Начни с <b>Сур, которые знаешь</b> (Аль-Фатиха, Аль-Ихляс, Аль-Фаляк, Ан-Нас).",
          "Открой Коран с <b>«Аузу биллях...» + «Бисмиллях...»</b> перед чтением.",
          "<b>Минимум 1 страница в день</b> — это 20 джузов за год (почти весь Коран).",
          "Читай с <b>таджвидом</b> (правила произношения). YouTube: «таджвид для начинающих».",
          "После чтения — <b>подумай над смыслом</b>. Используй перевод на русский.",
          "Лучшее время — <b>после Фаджра</b>. Сердце чистое, голова свежая.",
          "Цель — <b>хатм за год</b>: 4 страницы в день = полный Коран за ~9 месяцев.",
        ],
        tip: "Приложение «Коран» (Quran.com) — есть аудио, перевод и транслитерация. Слушай пока едешь.",
      },
      {
        icon: "🤲", title: "Утренние и вечерние азкары",
        hadith: "«Кто читает аятуль-курси после каждого намаза — ничто не помешает ему войти в Рай» — Насаи",
        steps: [
          "<b>Утром (после Фаджра):</b>",
          "Аятуль-Курси — 1 раз (Сура 2:255)",
          "«Субханаллах» — 33 раза | «Альхамдулиллях» — 33 раза | «Аллаху Акбар» — 34 раза",
          "Сура Аль-Ихляс, Аль-Фаляк, Ан-Нас — по 3 раза каждую",
          "Дуа от сглаза: «Бисмилляхиллязи ля ядурру...» — 3 раза",
          "<b>Вечером (после Магриба):</b> те же азкары +",
          "«Астагфируллах» — 100 раз (просьба о прощении)",
          "«Субханаллах ва бихамдихи» — 100 раз",
        ],
        tip: "Весь комплект занимает 7-10 минут. Делай пока едешь в транспорте или лежишь в постели.",
      },
    ]
  },
  {
    cat: "Здоровье", catClass: "cat-health",
    items: [
      {
        icon: "💪", title: "Тренировка — план с учётом ключицы",
        warning: "⚠️ Спица в правой ключице. Запрещено: жим штанги лёжа, тяга к подбородку, отжимания с широкой постановкой, упражнения с нагрузкой на правое плечо.",
        steps: [
          "<b>ПОНЕДЕЛЬНИК / ЧЕТВЕРГ — Ноги + Кор:</b>",
          "Разминка 5 мин: прыжки на месте, круговые движения тазом, наклоны",
          "Приседания: 4×15 | Выпады: 3×12 | Ягодичный мост: 4×20",
          "Планка: 3×45 сек | Скручивания: 3×20 | Подъём ног: 3×15",
          "<b>ВТОРНИК / ПЯТНИЦА — Спина + Бицепс (безопасно):</b>",
          "Тяга гантели одной рукой (левой акцент): 4×12",
          "Тяга верхнего блока нейтральным хватом: 4×10",
          "Подтягивания нейтральным хватом (если можешь): 3×макс",
          "Сгибание на бицепс нейтральным хватом: 3×12",
          "<b>СРЕДА / СУББОТА — Кардио + Растяжка:</b>",
          "30 мин быстрая ходьба или лёгкий бег",
          "Растяжка всего тела 15 мин (особенно шея, плечи, грудь)",
          "<b>ВОСКРЕСЕНЬЕ — отдых.</b> Нажми ℹ у привычки 'Тренировка' для плана на сегодня от ИИ.",
        ],
        tip: "Прогрессия нагрузки: каждые 2 недели добавляй +1 повторение или +0.5кг. Маленький прогресс > большие скачки.",
      },
      {
        icon: "🥗", title: "Правильное питание — принципы",
        hadith: "«Сын Адама не наполняет худшего сосуда, чем живот. Достаточно нескольких кусков, чтобы держать спину прямо. Если же необходимо больше — 1/3 еды, 1/3 воды, 1/3 воздуха» — Тирмизи",
        steps: [
          "<b>Завтрак (обязательно):</b> яйца + овсянка или яйца + хлеб цельнозерновой + чай",
          "<b>Обед:</b> белок (курица/говядина/рыба) + гарнир (рис/гречка) + овощи",
          "<b>Ужин:</b> лёгкое — творог, яйца, овощи. За 2-3 часа до сна.",
          "Воды — <b>2 литра в день</b>. Начни утро со стакана воды.",
          "<b>Убери:</b> газировку, фастфуд, сладкое (конфеты, торты), чипсы",
          "<b>Добавь:</b> орехи, фрукты, овощи, кефир, творог",
          "Не ешь стоя или на ходу — <b>сидя, медленно, с намерением</b>.",
          "Читай <b>«Бисмиллях»</b> перед едой и <b>«Альхамдулиллях»</b> после.",
        ],
        tip: "Приготовь еду на 2-3 дня вперёд (meal prep). Воскресенье — готовишь на неделю. Сэкономишь время и деньги.",
      },
      {
        icon: "😴", title: "Режим сна — как выспаться правильно",
        steps: [
          "<b>Ложись до 23:00</b> — после полуночи сон менее восстанавливающий.",
          "<b>Вставай в одно время</b> — даже в выходные. Биологические часы.",
          "<b>За 1 час до сна:</b> никакого яркого света, синего экрана, стрессовых новостей.",
          "Проветри комнату или открой форточку — прохладный воздух улучшает сон.",
          "Прочитай <b>Аятуль-Курси</b> и суры перед сном — успокаивает.",
          "Ложись на <b>правый бок</b> — Сунна Пророка ﷺ.",
          "Если не можешь заснуть — не лежи со смартфоном. Попробуй дышать: 4 сек вдох, 4 держишь, 6 сек выдох.",
          "<b>Не спи днём дольше 20 минут</b> — нарушит ночной сон.",
        ],
        tip: "Режим важнее часов. 7 часов в одно время лучше чем 9 в разное. Установи будильник не только на подъём, но и на «иди спать».",
      },
    ]
  },
  {
    cat: "Развитие", catClass: "cat-growth",
    items: [
      {
        icon: "📚", title: "Как читать книги эффективно",
        hadith: "«Первое слово Корана было «Читай!» — Аллах начал откровение с призыва к знанию» — Тафсир",
        steps: [
          "<b>Перед чтением:</b> задай себе вопрос — «Что я хочу узнать из этой книги?»",
          "Читай <b>10-30 страниц в день</b> — это 1-2 книги в месяц.",
          "Делай <b>заметки карандашом</b> или в телефоне — ключевые идеи своими словами.",
          "После главы — <b>закрой книгу и скажи себе что запомнил</b>.",
          "<b>Не читай несколько книг одновременно</b> — доведи одну до конца.",
          "<b>Что читать:</b> биографии успешных людей, исламская литература, психология, бизнес, навыки.",
          "Рекомендуется: «Атомные привычки» (Клир), «Думай медленно решай быстро» (Канеман), «Сила воли» (МакГонигал), «Не теряй голову» (Исламская психология).",
        ],
        tip: "Лучшее время — утром после Фаджра или вечером вместо соцсетей. Замени 30 минут телефона на книгу.",
      },
      {
        icon: "🧠", title: "Как учить новый навык (30 мин в день)",
        steps: [
          "<b>Выбери 1-2 навыка максимум.</b> Больше — распыляешься и не освоишь ни одного.",
          "Используй метод <b>«Фейнман»</b>: после изучения — объясни тему простыми словами вслух.",
          "<b>Практика важнее теории</b>. Python — пиши код. Английский — говори. Не только смотри видео.",
          "Составь <b>план обучения</b>: что нужно выучить за 30 дней? Разбей на темы.",
          "<b>30 минут фокуса</b> эффективнее 3 часов с телефоном. Режим Pomodoro: 25 мин работа, 5 мин отдых.",
          "Записывай что <b>сделал за сессию</b> в трекере навыков — это мотивирует.",
          "<b>Ресурсы:</b> Python — freeCodeCamp, Stepik. Английский — Duolingo + разговорный клуб. Ораторство — читай вслух каждый день.",
        ],
        tip: "10,000 часов по Гладуэллу — это 27 лет по 1 часу в день. Но 1000 часов = уже профи. 3 часа в день = профи за год.",
      },
    ]
  },
  {
    cat: "Мышление", catClass: "cat-mindset",
    items: [
      {
        icon: "🙏", title: "Дневник благодарности — техника",
        hadith: "«Если вы будете благодарны — Я увеличу вам (блага)» — Коран 14:7",
        steps: [
          "Каждый вечер записывай <b>3 конкретные вещи</b> за которые благодарен.",
          "Не «я благодарен за жизнь» — а <b>конкретно</b>: «Сегодня я поел горячую еду. Альхамдулиллях.»",
          "Добавь <b>почему это хорошо</b>: «Я позвонил маме — это важно потому что...»",
          "Делай это <b>письменно</b>, не в голове. Рука активирует другие части мозга.",
          "Постепенно мозг начнёт <b>автоматически замечать хорошее</b> — не плохое.",
          "Добавь к этому <b>«Альхамдулиллях»</b> 100 раз в день — каждый раз когда что-то идёт хорошо.",
        ],
        tip: "Исследования Гарварда: люди пишущие благодарность 3 недели — на 25% счастливее. Это буквально меняет нейронные связи.",
      },
      {
        icon: "🤐", title: "Не жаловаться — практика сабр",
        hadith: "«Удивительно дело верующего: всё для него является благом. Если его постигает радость — он благодарит. Если беда — терпит» — Муслим",
        steps: [
          "Надень <b>резинку на запястье</b>. Поймал себя на жалобе — переодень на другую руку.",
          "Цель — <b>21 день без жалоб</b>. Сбился — начинаешь заново. Это меняет психику.",
          "Замени жалобу на <b>вопрос-решение</b>: вместо «всё плохо» — «что я могу изменить?»",
          "Не жалуйся в соцсетях — <b>это усиливает негатив</b> и не решает проблему.",
          "<b>Говори «Альхамдулиллях»</b> даже когда плохо — это не притворство, это тренировка восприятия.",
          "Отличай жалобу от обращения за помощью — <b>просить совета можно</b>, ныть нельзя.",
        ],
        tip: "Жалоба — это трата энергии без результата. Каждый раз когда хочется пожаловаться — спроси: «Это решает проблему?» Нет — молчи и действуй.",
      },
    ]
  },
  {
    cat: "Дисциплина", catClass: "cat-disc",
    items: [
      {
        icon: "🥶", title: "Холодный душ — как начать",
        steps: [
          "<b>Неделя 1:</b> заканчивай обычный душ 30 секундами холодной воды.",
          "<b>Неделя 2:</b> 60 секунд холодной в конце.",
          "<b>Неделя 3:</b> начинай сразу с холодной, держись 2 минуты.",
          "Во время холодного душа — <b>дыши глубоко</b>. Вдох через нос, выдох через рот.",
          "<b>Не зажимайся</b> — расслабь мышцы, стой ровно, позволь воде.",
          "Эффект: выброс <b>норадреналина +300%</b>, эндорфины, бодрость на 4-6 часов, тренировка силы воли.",
          "После душа — <b>«Альхамдулиллях»</b>. Ты сделал то, что большинство не делают.",
        ],
        tip: "Холодный душ — это не наказание, это тренировка. Первые 10 секунд — самые сложные. После них легче. Как в жизни.",
      },
      {
        icon: "⏰", title: "Встать до Фаджра — Тахаджуд",
        hadith: "«Господь наш нисходит каждую ночь к ближайшему небу когда остаётся последняя треть ночи и говорит: Кто взывает ко Мне — Я отвечу» — Бухари",
        steps: [
          "Поставь будильник за <b>30-40 минут до Фаджра</b>.",
          "Когда встал — сразу <b>умойся холодной водой</b>. Это прогоняет сон.",
          "Соверши <b>2 ракаата Тахаджуд</b> — это самый ценный добровольный намаз.",
          "Потом — <b>личное дуа</b>. Говори с Аллахом своими словами. О чём болит — говори.",
          "После — <b>Виртр</b> (1 или 3 ракаата) если не читал после Иша.",
          "Используй оставшееся время до Фаджра — <b>учись, читай Коран, планируй день</b>.",
          "Аллах отвечает на дуа в этот час. <b>Не трать его на телефон.</b>",
        ],
        tip: "Это самое продуктивное время в сутках. Пока все спят — ты растёшь. Через месяц это станет лучшей частью твоего дня.",
      },
    ]
  },
  {
    cat: "Уход за кожей", catClass: "cat-skin",
    items: [
      {
        icon: "🧴", title: "Утренний уход — пошаговый ритуал",
        steps: [
          "<b>Шаг 1 — Умывание:</b> вода комнатной температуры, мягкая пенка или гель (без мыла). Массируй 30-40 секунд подушечками пальцев. Не три — именно массируй. Промокни полотенцем.",
          "<b>Шаг 2 — Тоник/эссенция (опционально):</b> если есть — наноси ватным диском или ладонями сразу после умывания. Готовит кожу к крему.",
          "<b>Шаг 3 — Сыворотка (опционально):</b> 2-3 капли, лёгкими вбивающими движениями. Нацелена на конкретную проблему (акне, тусклость, пятна).",
          "<b>Шаг 4 — Увлажняющий крем:</b> наноси на ещё чуть влажную кожу (30 сек после умывания). Утром — лёгкий гель/флюид. Немного, без втирания.",
          "<b>Шаг 5 — SPF 30-50:</b> ОБЯЗАТЕЛЬНО, каждый день. Последний шаг. Подожди 2-3 минуты перед макияжем. Без SPF — весь остальной уход почти бессмысленен.",
        ],
        tip: "Утренний уход занимает 3-4 минуты. Выполняй пока закипает чайник. Последовательность важна: от лёгкого к плотному.",
      },
      {
        icon: "🌙", title: "Вечерний уход — восстановление ночью",
        steps: [
          "<b>Шаг 1 — Первое очищение:</b> если был SPF/макияж — сначала масло или мицеллярная вода. Это растворяет жирорастворимые загрязнения.",
          "<b>Шаг 2 — Второе очищение:</b> мягкая пенка 60 секунд. Массируй. Смой. Это самый важный шаг — кожа восстанавливается только на чистой поверхности.",
          "<b>Шаг 3 — Активные ингредиенты (вечером):</b> ретинол, кислоты (BHA/AHA), ниацинамид. Используй только вечером — утром они не работают или дают раздражение.",
          "<b>Шаг 4 — Увлажнение:</b> вечером можно плотнее — ночной крем или гель. Кожа активно регенерирует во сне (23:00 - 03:00 — пик восстановления).",
          "<b>Бонус — масло/бальзам для губ:</b> наноси перед сном. За ночь губы восстанавливаются.",
        ],
        tip: "Никогда не засыпай с SPF и загрязнениями на лице — это ускоряет старение. Вечерний уход = инвестиция в молодость кожи.",
      },
      {
        icon: "💧", title: "Еженедельный уход — глубокое обновление",
        steps: [
          "<b>1-2 раза в неделю — пилинг/скраб:</b> удаляет отмершие клетки. Химический пилинг (кислоты) мягче и эффективнее физического. BHA — для жирной кожи. AHA — для тусклой и сухой.",
          "<b>1-2 раза в неделю — маска:</b> глиняная маска очищает поры жирной кожи. Тканевая маска — увлажняет. Выбирай по типу кожи.",
          "<b>Питание и кожа:</b> сахар, молочка, жирное = воспаления и акне у многих людей. Вода 2л/день = естественное увлажнение. Омега-3 (рыба, грецкий орех) = здоровый барьер кожи.",
          "<b>Сон и кожа:</b> меньше 6 часов = тёмные круги, тусклость, замедленное заживление прыщей. Сон до 23:00 критичен — пик выработки гормона роста и регенерации.",
          "<b>Стресс и кожа:</b> кортизол = воспаления, акне, экзема. Намаз, дуа, прогулки — это не просто духовное, это и уход за кожей через снижение кортизола.",
        ],
        tip: "Лучшие продукты для кожи: ниацинамид (пятна/поры), ретинол (морщины/текстура), SPF (защита), увлажнение (барьер). Не нужно 20 продуктов — нужны правильные 4-5.",
      },
    ]
  },
  {
    cat: "Лукс (Looksmaxxing)", catClass: "cat-lux",
    items: [
      {
        icon: "👄", title: "Мьюинг — правильная позиция языка",
        steps: [
          "<b>Правильная позиция:</b> весь язык (включая заднюю часть) плотно прижат к нёбу. Кончик языка — за верхними зубами, но не касается их.",
          "<b>Зубы:</b> слегка сомкнуты или в контакте (не разжаты, не сжаты с усилием). Губы закрыты.",
          "<b>Дыхание:</b> только носом. Ротовое дыхание — главный враг лица. Провоцирует удлинение лица, опускание скул, плохой прикус.",
          "<b>Практика:</b> мьюинг не 'упражнение на 10 минут' — это 24/7 позиция. Сначала забываешь, потом становится автоматическим (3-6 месяцев).",
          "<b>Результаты при правильной практике:</b> выраженные скулы, подтянутая нижняя часть лица, улучшенный прикус, лучше дыхание.",
          "<b>Проверь себя:</b> смотришь в телефон — язык на нёбе? Едешь в транспорте — язык на нёбе? Это привычка осознанности.",
        ],
        tip: "Результаты видны через 6-18 месяцев при постоянной практике. Ускоряет: правильное питание (твёрдая еда), жевательные нагрузки, хорошая осанка.",
      },
      {
        icon: "🧍", title: "Осанка и уверенность тела",
        steps: [
          "<b>Базовая позиция стоя:</b> ноги на ширине плеч, вес равномерно. Колени чуть согнуты (не заблокированы). Таз нейтральный (не вперёд, не назад).",
          "<b>Спина:</b> представь нитку из макушки тянущую тебя вверх. Позвоночник вытягивается естественно — без напряжения.",
          "<b>Плечи:</b> назад и вниз (не вверх к ушам). Это открывает грудь. Избегай сутулости — она сигнализирует о неуверенности.",
          "<b>Голова:</b> подбородок параллельно полу. Не задирай вверх, не опускай вниз. Взгляд прямо.",
          "<b>При сидении:</b> спина прямая, оба предплечья на столе или подлокотниках. Монитор на уровне глаз. Ноги на полу.",
          "<b>Упражнения для осанки:</b> тяга к поясу, подтягивания, ягодичный мост, планка. 10 минут в день — кардинальное улучшение за месяц.",
          "<b>Приложение:</b> Posture Reminder — напоминает проверить осанку каждые 30-60 минут.",
        ],
        tip: "Хорошая осанка добавляет визуально 3-5 см роста и моментально делает тебя увереннее. Это бесплатный апгрейд внешности.",
      },
      {
        icon: "💈", title: "Уход за волосами — полное руководство",
        steps: [
          "<b>Как часто мыть:</b> жирные волосы — каждые 1-2 дня, нормальные — 2-3 раза в неделю, сухие — 2 раза в неделю. Слишком часто = пересыхание и больше жира.",
          "<b>Шампунь:</b> наноси на кожу головы, массируй 1-2 минуты. Не на концы — они не нуждаются. Хорошо смывай — остатки шампуня = перхоть.",
          "<b>Кондиционер:</b> на длину волос, избегай кожи головы. Держи 2-3 минуты. Смывай прохладной водой — закрывает чешуйки, блеск и гладкость.",
          "<b>Сушка:</b> не три полотенцем — промокай. Феном на средней температуре с расстояния 15 см. Термозащита при любом нагреве.",
          "<b>Питание волос:</b> биотин (яйца, орехи), цинк (семечки, говядина), железо, омега-3 (рыба). Выпадение волос чаще от дефицитов, чем от генетики.",
          "<b>Подбор стрижки:</b> форма лица определяет идеальную стрижку. Квадратное — мягкие линии. Круглое — объём сверху. Прямоугольное — текстура по бокам. Oval — любая.",
        ],
        tip: "Правильная стрижка меняет внешность больше, чем большинство других вещей. Найди хорошего барбера и ходи к нему каждые 3-4 недели.",
      },
      {
        icon: "💪", title: "Тренировки для внешности — полный план",
        warning: "⚠️ Учти: спица в правой ключице. Исключить: жим штанги, тяга к подбородку, широкие отжимания, нагрузка на правое плечо.",
        steps: [
          "<b>ПОНЕДЕЛЬНИК — Ноги (объём + форма):</b>",
          "Приседания 4×15 | Болгарские выпады 3×12 | Жим ногами 4×12 | Ягодичный мост 4×20 | Разгибания ног 3×15",
          "<b>ВТОРНИК — Спина + Бицепс (безопасно для плеча):</b>",
          "Тяга верхнего блока нейтральным хватом 4×10 | Тяга гантели одной рукой 4×12 | Горизонтальная тяга 4×10 | Сгибание на бицепс 3×12 | Молоток 3×12",
          "<b>СРЕДА — Кор + Шея (Лукс!):</b>",
          "Планка 4×60 сек | Скручивания 4×20 | Подъём ног 4×15 | Вакуум живота 3×30 сек | Упражнения на шею (ISO сопротивление) 4 направления × 30 сек",
          "<b>ЧЕТВЕРГ — Ноги 2 (акцент ягодицы):</b>",
          "Выпады в ходьбе 4×12 | Румынская тяга 4×12 | Сумо-приседания 4×15 | Разведение ног 4×20 | Икры 4×20",
          "<b>ПЯТНИЦА — Грудь + Трицепс (без нагрузки на правое плечо):</b>",
          "Отжимания узкой постановкой 4×15 | Сведение рук в тренажёре 4×12 | Отжимания от скамьи (обр. grip) 3×15 | Жим гантели одной рукой лёжа — только левой 3×10",
          "<b>СУББОТА — Кардио + Растяжка + Лукс:</b>",
          "30 мин быстрая ходьба/лёгкий бег | Растяжка всего тела 15 мин | Мьюинг-осознанность 5 мин | Массаж лица роллером (опционально)",
          "<b>ВОСКРЕСЕНЬЕ — Активный отдых:</b> прогулка 8000+ шагов, плавание, йога. Без интенсивных нагрузок.",
        ],
        tip: "Прогрессия: каждые 2 недели +1 повторение или +0.5кг. Сон 7-8 часов = 60% результата. Белок 1.6-2г/кг веса в день.",
      },
      {
        icon: "🚫", title: "Питание для внешности — что убрать и добавить",
        steps: [
          "<b>УБРАТЬ (главные враги внешности):</b> сахар, газировка, сладкие соки, фастфуд, рафинированные углеводы (белый хлеб, печенье), трансжиры.",
          "<b>ДОБАВИТЬ — Белок (для мышц и волос):</b> курица, говядина, яйца, творог, рыба. Цель: 1.6-2г на кг веса. 70кг = 112-140г белка в день.",
          "<b>ДОБАВИТЬ — Антиоксиданты (для кожи):</b> ягоды, шпинат, орехи, авокадо, зелёный чай. Витамин С = коллаген = упругая кожа.",
          "<b>ДОБАВИТЬ — Омега-3 (кожа + мозг + суставы):</b> жирная рыба (лосось, скумбрия) 2-3 раза в неделю. Или омега-3 в капсулах.",
          "<b>ДОБАВИТЬ — Цинк (для тестостерона и кожи):</b> тыквенные семечки, говядина, морепродукты. Дефицит цинка = акне + выпадение волос.",
          "<b>Питьё:</b> вода 2л+, зелёный чай, травяные чаи. Алкоголь разрушает коллаген, сушит кожу, снижает тестостерон.",
          "<b>Режим приёма:</b> 3-4 раза в день, не пропускать завтрак, не есть за 2-3 часа до сна. 'Бисмиллях' перед едой, 'Альхамдулиллях' после.",
        ],
        tip: "Правило 80/20: 80% времени ешь правильно, 20% — позволяй себе. Это устойчиво. 100% строгость = срывы.",
      },
    ]
  },
];

let guideLoaded = false;

function loadGuide() {
    if (guideLoaded) return;
    guideLoaded = true;
    renderGuide('');

    document.getElementById('guide-search').addEventListener('input', e => {
        renderGuide(e.target.value.toLowerCase().trim());
    });
}

function renderGuide(query) {
    const container = document.getElementById('guide-content');
    container.innerHTML = '';

    GUIDE_DATA.forEach(section => {
        const items = section.items.filter(item => {
            if (!query) return true;
            return item.title.toLowerCase().includes(query) ||
                   (item.steps || []).some(s => s.toLowerCase().includes(query));
        });
        if (!items.length) return;

        const sec = document.createElement('div');
        sec.className = 'guide-section';
        sec.innerHTML = `<div class="guide-section-title">${section.cat}</div>`;

        items.forEach(item => {
            const card = document.createElement('div');
            card.className = 'guide-card';
            const stepsHtml = (item.steps || []).map(s =>
                `<li>${s}</li>`).join('');
            const hadithHtml = item.hadith
                ? `<div class="guide-hadith">${item.hadith}</div>` : '';
            const warnHtml = item.warning
                ? `<div class="guide-warning">${item.warning}</div>` : '';
            const tipHtml = item.tip
                ? `<div class="guide-tip-box"><b>Совет:</b> ${item.tip}</div>` : '';

            card.innerHTML = `
                <div class="guide-card-header">
                    <span class="guide-card-icon">${item.icon}</span>
                    <span class="guide-card-title">${item.title}
                        <span class="cat-tag ${section.catClass}">${section.cat}</span>
                    </span>
                    <span class="guide-card-arrow">▶</span>
                </div>
                <div class="guide-card-body">
                    ${hadithHtml}
                    ${warnHtml}
                    <ol class="guide-steps">${stepsHtml}</ol>
                    ${tipHtml}
                </div>`;

            card.querySelector('.guide-card-header').onclick = () => {
                card.classList.toggle('open');
            };
            sec.appendChild(card);
        });
        container.appendChild(sec);
    });
}

// ── Init ──
loadDashboard();

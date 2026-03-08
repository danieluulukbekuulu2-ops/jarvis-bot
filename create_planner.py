"""Generate personal 1% daily improvement planner as Excel file."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta

wb = openpyxl.Workbook()

# ── Colors ──
DARK_GREEN  = PatternFill("solid", fgColor="1B5E20")
GREEN       = PatternFill("solid", fgColor="4CAF50")
LIGHT_GREEN = PatternFill("solid", fgColor="C8E6C9")
GOLD        = PatternFill("solid", fgColor="FFF8E1")
WHITE       = PatternFill("solid", fgColor="FFFFFF")
GRAY        = PatternFill("solid", fgColor="F5F5F5")
DARK_BLUE   = PatternFill("solid", fgColor="0D47A1")
BLUE        = PatternFill("solid", fgColor="1565C0")
LIGHT_BLUE  = PatternFill("solid", fgColor="E3F2FD")
DARK_PURPLE = PatternFill("solid", fgColor="4A148C")
PURPLE      = PatternFill("solid", fgColor="7B1FA2")
LIGHT_PURP  = PatternFill("solid", fgColor="F3E5F5")
DARK_ORANGE = PatternFill("solid", fgColor="E65100")
ORANGE      = PatternFill("solid", fgColor="FF9800")
DARK_TEAL   = PatternFill("solid", fgColor="004D40")
TEAL        = PatternFill("solid", fgColor="00796B")
LIGHT_TEAL  = PatternFill("solid", fgColor="E0F2F1")

def hf(color="FFFFFF", size=13, bold=True, italic=False):
    return Font(name="Calibri", bold=bold, italic=italic, color=color, size=size)

thin_border = Border(
    left=Side(style="thin", color="BDBDBD"),
    right=Side(style="thin", color="BDBDBD"),
    top=Side(style="thin", color="BDBDBD"),
    bottom=Side(style="thin", color="BDBDBD"),
)
thick_border = Border(
    left=Side(style="medium", color="9E9E9E"),
    right=Side(style="medium", color="9E9E9E"),
    top=Side(style="medium", color="9E9E9E"),
    bottom=Side(style="medium", color="9E9E9E"),
)

center    = Alignment(horizontal="center", vertical="center", wrap_text=True)
left_wrap = Alignment(horizontal="left",   vertical="center", wrap_text=True)

today = datetime.now().date()


def style_range(ws, row, col_start, col_end, fill=None, font=None, alignment=None, border=None):
    b = border or thin_border
    for c in range(col_start, col_end + 1):
        cell = ws.cell(row=row, column=c)
        if fill:      cell.fill      = fill
        if font:      cell.font      = font
        if alignment: cell.alignment = alignment
        cell.border = b


def title_row(ws, text, cols, fill, size=15, row=1):
    end_col = get_column_letter(cols)
    ws.merge_cells(f"A{row}:{end_col}{row}")
    ws[f"A{row}"] = text
    ws[f"A{row}"].font      = hf(size=size)
    ws[f"A{row}"].fill      = fill
    ws[f"A{row}"].alignment = center
    ws.row_dimensions[row].height = 30


def sub_title(ws, text, cols, fill, color="FFFFFF", size=10, row=2):
    end_col = get_column_letter(cols)
    ws.merge_cells(f"A{row}:{end_col}{row}")
    ws[f"A{row}"] = text
    ws[f"A{row}"].font      = hf(color=color, size=size, bold=False, italic=True)
    ws[f"A{row}"].fill      = fill
    ws[f"A{row}"].alignment = center


# ══════════════════════════════════════════════════════════════
# SHEET 1 — Daily Habit Tracker
# ══════════════════════════════════════════════════════════════
ws1 = wb.active
ws1.title = "Daily Tracker"
ws1.sheet_properties.tabColor = "4CAF50"
ws1.freeze_panes = "C4"

habits = [
    ("🕌 Fajr namaz",             "Deen"),
    ("🕌 Dhuhr namaz",            "Deen"),
    ("🕌 Asr namaz",              "Deen"),
    ("🕌 Maghrib namaz",          "Deen"),
    ("🕌 Isha namaz",             "Deen"),
    ("📖 Quran (min 1 page)",     "Deen"),
    ("🤲 Morning dua / zikr",     "Deen"),
    ("🤲 Evening dua / zikr",     "Deen"),
    ("💪 Workout",                "Health"),
    ("🥗 Healthy eating",         "Health"),
    ("😴 Sleep 7-8 hrs",          "Health"),
    ("📵 No phone before sleep",  "Health"),
    ("📚 Read 10+ pages",         "Growth"),
    ("🧠 Learn skill 30 min",     "Growth"),
    ("💻 Work on project",        "Growth"),
    ("🙏 Gratitude journal",      "Mindset"),
    ("🤐 No complaining",         "Mindset"),
    ("🤝 Help someone",           "Mindset"),
    ("🥶 Cold shower",            "Discipline"),
    ("⏰ Wake before Fajr",       "Discipline"),
]

SCORE_COL = 33
TOTAL_COLS = SCORE_COL

title_row(ws1, "1% BETTER EVERY DAY — DAILY HABIT TRACKER", TOTAL_COLS, DARK_GREEN, size=16)
sub_title(ws1, '"Самые любимые дела перед Аллахом — постоянные, даже если малые"  (Бухари, Муслим)',
          TOTAL_COLS, LIGHT_GREEN, color="1B5E20")

ws1.column_dimensions["A"].width = 28
ws1.column_dimensions["B"].width = 12

# day headers
for d in range(30):
    col = d + 3
    day = today + timedelta(days=d)
    cell = ws1.cell(row=3, column=col, value=day.strftime("%d.%m"))
    cell.font      = hf(size=9)
    cell.fill      = GREEN
    cell.alignment = center
    ws1.column_dimensions[get_column_letter(col)].width = 5.5

for col_lbl, hdr in [(1, "Habit"), (2, "Category"), (SCORE_COL, "Score %")]:
    c = ws1.cell(row=3, column=col_lbl, value=hdr)
    c.font      = hf(size=11)
    c.fill      = DARK_GREEN
    c.alignment = center
ws1.column_dimensions[get_column_letter(SCORE_COL)].width = 10

cat_fills = {"Deen": GOLD, "Health": LIGHT_GREEN, "Growth": LIGHT_BLUE,
             "Mindset": LIGHT_PURP, "Discipline": LIGHT_TEAL}

for i, (habit, cat) in enumerate(habits):
    row = 4 + i
    fill = cat_fills.get(cat, WHITE)
    style_range(ws1, row, 1, SCORE_COL, fill=fill)
    ws1.cell(row=row, column=1, value=habit).font      = hf(color="212121", size=11, bold=False)
    ws1.cell(row=row, column=1).alignment              = left_wrap
    ws1.cell(row=row, column=2, value=cat).font        = hf(color="757575", size=9, bold=False)
    ws1.cell(row=row, column=2).alignment              = center
    for d in range(30):
        ws1.cell(row=row, column=d + 3).alignment = center
    sc = get_column_letter(3)
    ec = get_column_letter(32)
    formula = f'=COUNTIF({sc}{row}:{ec}{row},"1")/30*100'
    ws1.cell(row=row, column=SCORE_COL, value=formula).font = hf(color="1B5E20", size=10)
    ws1.cell(row=row, column=SCORE_COL).alignment = center
    ws1.cell(row=row, column=SCORE_COL).number_format = '0"%"'

total_row = 4 + len(habits)
style_range(ws1, total_row, 1, SCORE_COL, fill=DARK_GREEN)
ws1.cell(row=total_row, column=1, value="DAILY SCORE").font = hf(size=11)
ws1.cell(row=total_row, column=1).alignment = center
for d in range(30):
    col = d + 3
    cl = get_column_letter(col)
    f = f'=COUNTIF({cl}4:{cl}{total_row-1},"1")/{len(habits)}*100'
    c = ws1.cell(row=total_row, column=col, value=f)
    c.font = hf(size=9); c.fill = DARK_GREEN; c.alignment = center
    c.number_format = '0"%"'

ws1.row_dimensions[total_row].height = 22

ir = total_row + 2
ws1.cell(row=ir,   column=1, value="Как использовать:").font        = hf(color="1B5E20", size=10)
ws1.cell(row=ir+1, column=1, value="Ставь 1 если выполнил, оставь пустым если нет.").font = hf(color="757575", size=9, bold=False)
ws1.cell(row=ir+2, column=1, value="Цель: 70%+ каждый день. Маленькие постоянные шаги = огромный результат.").font = hf(color="757575", size=9, bold=False)
ws1.cell(row=ir+3, column=1, value="Золотой = Deen | Зелёный = Health | Синий = Growth | Фиолетовый = Mindset | Бирюзовый = Discipline").font = hf(color="757575", size=9, bold=False)


# ══════════════════════════════════════════════════════════════
# SHEET 2 — Books Tracker
# ══════════════════════════════════════════════════════════════
ws2 = wb.create_sheet("Books")
ws2.sheet_properties.tabColor = "1565C0"

title_row(ws2, "READING TRACKER — BOOKS", 8, DARK_BLUE, size=15)
sub_title(ws2, '"Читай! Во имя Господа твоего, Который сотворил"  (Коран 96:1)',
          8, LIGHT_BLUE, color="0D47A1")

book_headers = ["#", "Title", "Author", "Genre", "Total Pages", "Current Page", "Progress %", "Status", "Notes"]
book_widths  = [5, 35, 22, 15, 13, 14, 12, 12, 30]

for i, (h, w) in enumerate(zip(book_headers, book_widths)):
    col = i + 1
    c = ws2.cell(row=3, column=col, value=h)
    c.font = hf(size=11); c.fill = BLUE; c.alignment = center
    ws2.column_dimensions[get_column_letter(col)].width = w

for row in range(4, 54):
    num = row - 3
    fill = LIGHT_BLUE if num % 2 == 0 else WHITE
    style_range(ws2, row, 1, 9, fill=fill, alignment=left_wrap)
    ws2.cell(row=row, column=1, value=num).font      = hf(color="757575", size=9, bold=False)
    ws2.cell(row=row, column=1).alignment            = center
    # Progress formula
    c = ws2.cell(row=row, column=7, value=f'=IF(E{row}>0,F{row}/E{row}*100,0)')
    c.font = hf(color="1565C0", size=10); c.alignment = center; c.number_format = '0"%"'
    # Status default
    ws2.cell(row=row, column=8).alignment = center

# Monthly reading goal section
gr = 55
ws2.merge_cells(f"A{gr}:I{gr}")
ws2[f"A{gr}"] = "READING GOALS"
ws2[f"A{gr}"].font = hf(size=12); ws2[f"A{gr}"].fill = DARK_BLUE; ws2[f"A{gr}"].alignment = center

month_headers = ["Month", "Goal (books)", "Finished", "% Done", "Favorite Book"]
month_widths  = [15, 15, 12, 12, 40]
for i, (h, w) in enumerate(zip(month_headers, month_widths)):
    c = ws2.cell(row=gr+1, column=i+1, value=h)
    c.font = hf(size=10); c.fill = BLUE; c.alignment = center

months = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
          "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
for i, m in enumerate(months):
    row = gr + 2 + i
    fill = LIGHT_BLUE if i % 2 == 0 else WHITE
    style_range(ws2, row, 1, 5, fill=fill, alignment=left_wrap)
    ws2.cell(row=row, column=1, value=m).font = hf(color="212121", size=10, bold=False)
    ws2.cell(row=row, column=2, value=2).font = hf(color="212121", size=10, bold=False)  # goal
    ws2.cell(row=row, column=4, value=f'=IF(B{row}>0,C{row}/B{row}*100,0)').number_format = '0"%"'


# ══════════════════════════════════════════════════════════════
# SHEET 3 — Skills / Learning Tracker
# ══════════════════════════════════════════════════════════════
ws3 = wb.create_sheet("Skills")
ws3.sheet_properties.tabColor = "7B1FA2"

title_row(ws3, "SKILL LEARNING TRACKER — 10,000 HOURS RULE", 9, DARK_PURPLE, size=15)
sub_title(ws3, '"Кто вышел в поиске знания — тот на пути Аллаха"  (Тирмизи)',
          9, LIGHT_PURP, color="4A148C")

skill_headers = ["Skill", "Category", "Start Date", "Target Hrs", "Done Hrs", "Progress %", "Daily Log (hrs)", "Notes", "Level"]
skill_widths  = [25, 15, 13, 13, 12, 12, 14, 30, 12]

for i, (h, w) in enumerate(zip(skill_headers, skill_widths)):
    c = ws3.cell(row=3, column=i+1, value=h)
    c.font = hf(size=11); c.fill = PURPLE; c.alignment = center
    ws3.column_dimensions[get_column_letter(i+1)].width = w

for row in range(4, 24):
    fill = LIGHT_PURP if (row-4) % 2 == 0 else WHITE
    style_range(ws3, row, 1, 9, fill=fill, alignment=left_wrap)
    c = ws3.cell(row=row, column=6, value=f'=IF(D{row}>0,E{row}/D{row}*100,0)')
    c.font = hf(color="4A148C", size=10); c.alignment = center; c.number_format = '0"%"'

# Daily learning log
lr = 26
title_row(ws3, "DAILY LEARNING LOG", 5, DARK_PURPLE, size=13, row=lr)
log_headers = ["Date", "Skill", "Hours Spent", "What I Learned", "Next Session Plan"]
log_widths2  = [13, 20, 13, 40, 35]
for i, (h, w) in enumerate(zip(log_headers, log_widths2)):
    c = ws3.cell(row=lr+1, column=i+1, value=h)
    c.font = hf(size=10); c.fill = PURPLE; c.alignment = center
    ws3.column_dimensions[get_column_letter(i+1)].width = w

for row in range(lr+2, lr+92):
    d = today + timedelta(days=row - (lr+2))
    fill = LIGHT_PURP if (row-lr) % 2 == 0 else WHITE
    style_range(ws3, row, 1, 5, fill=fill, alignment=left_wrap)
    ws3.cell(row=row, column=1, value=d.strftime("%d.%m.%Y")).font = hf(color="212121", size=10, bold=False)
    ws3.cell(row=row, column=1).alignment = center


# ══════════════════════════════════════════════════════════════
# SHEET 4 — Weekly Reflection (Mухасаба)
# ══════════════════════════════════════════════════════════════
ws4 = wb.create_sheet("Weekly Reflection")
ws4.sheet_properties.tabColor = "E65100"

title_row(ws4, "WEEKLY REFLECTION — MUHASSABA (САМООТЧЁТ)", 7, DARK_ORANGE, size=15)
sub_title(ws4, '"Считайте себя прежде, чем вас посчитают"  (Умар ибн Хаттаб, р.а.)',
          7, PatternFill("solid", fgColor="FFF3E0"), color="E65100")

ref_headers = ["Week", "3 Победы", "3 Урока", "Главная трудность", "Исламская рефлексия", "Аят / Хадис недели", "Фокус на след. неделю"]
ref_widths   = [10, 30, 30, 28, 32, 30, 28]
for i, (h, w) in enumerate(zip(ref_headers, ref_widths)):
    c = ws4.cell(row=3, column=i+1, value=h)
    c.font = hf(size=11); c.fill = ORANGE; c.alignment = center
    ws4.column_dimensions[get_column_letter(i+1)].width = w

for week in range(1, 53):
    row = week + 3
    fill = PatternFill("solid", fgColor="FFF3E0") if week % 2 == 0 else WHITE
    style_range(ws4, row, 1, 7, fill=fill, alignment=left_wrap)
    ws4.cell(row=row, column=1, value=f"Week {week}").font = hf(color="E65100", size=10)
    ws4.cell(row=row, column=1).alignment = center
    ws4.row_dimensions[row].height = 60


# ══════════════════════════════════════════════════════════════
# SHEET 5 — Goals (90 Day Plan)
# ══════════════════════════════════════════════════════════════
ws5 = wb.create_sheet("Goals")
ws5.sheet_properties.tabColor = "00796B"

title_row(ws5, "90-DAY GOALS — 6 AREAS OF LIFE", 7, DARK_TEAL, size=15)
sub_title(ws5, '"Воистину, Аллах не меняет положения людей, пока они сами не изменят себя"  (Коран 13:11)',
          7, LIGHT_TEAL, color="004D40")

g_headers = ["Area", "90-Day Goal", "Current (1-10)", "Target (1-10)", "Key Actions", "Deadline", "Status"]
g_widths   = [22, 38, 15, 15, 40, 15, 14]
for i, (h, w) in enumerate(zip(g_headers, g_widths)):
    c = ws5.cell(row=3, column=i+1, value=h)
    c.font = hf(size=11); c.fill = TEAL; c.alignment = center
    ws5.column_dimensions[get_column_letter(i+1)].width = w

areas = [
    ("🕌 Deen / Духовность",   "Выучить 5 сур, 5 намазов без пропусков, Коран ежедневно",    "GOLD"),
    ("💪 Health / Здоровье",   "Тренировки 4x в неделю, питание, сон 7-8 часов",            "GREEN"),
    ("🧠 Skills / Навыки",     "Python до Intermediate, English B2, 6 книг за 90 дней",      "BLUE"),
    ("💰 Finance / Финансы",   "Увеличить доход на 30%, откладывать 20%, новый источник",    "TEAL"),
    ("🤝 Social / Отношения",  "Помогать людям, укреплять семью, найти ментора",             "PURPLE"),
    ("🧘 Mindset / Мышление",  "Благодарность, контроль эмоций, медитация / дуа утром",     "ORANGE"),
]

area_fills = {"GOLD": GOLD, "GREEN": LIGHT_GREEN, "BLUE": LIGHT_BLUE,
              "TEAL": LIGHT_TEAL, "PURPLE": LIGHT_PURP,
              "ORANGE": PatternFill("solid", fgColor="FFF3E0")}

for i, (area, goal, color_key) in enumerate(areas):
    row = 4 + i
    fill = area_fills[color_key]
    style_range(ws5, row, 1, 7, fill=fill, alignment=left_wrap)
    ws5.cell(row=row, column=1, value=area).font  = hf(color="212121", size=11)
    ws5.cell(row=row, column=2, value=goal).font  = hf(color="424242", size=10, bold=False)
    ws5.row_dimensions[row].height = 40

# Monthly milestones
mr = 12
title_row(ws5, "MONTHLY MILESTONES", 4, DARK_TEAL, size=13, row=mr)
m_headers = ["Month", "Main Goal", "Result", "Score (1-10)"]
m_widths2  = [15, 50, 40, 15]
for i, (h, w) in enumerate(zip(m_headers, m_widths2)):
    c = ws5.cell(row=mr+1, column=i+1, value=h)
    c.font = hf(size=10); c.fill = TEAL; c.alignment = center
    ws5.column_dimensions[get_column_letter(i+1)].width = w

for i, m in enumerate(months):
    row = mr + 2 + i
    fill = LIGHT_TEAL if i % 2 == 0 else WHITE
    style_range(ws5, row, 1, 4, fill=fill, alignment=left_wrap)
    ws5.cell(row=row, column=1, value=m).font = hf(color="212121", size=10, bold=False)
    ws5.row_dimensions[row].height = 35


# ══════════════════════════════════════════════════════════════
# SHEET 6 — Mood & Energy Tracker
# ══════════════════════════════════════════════════════════════
ws6 = wb.create_sheet("Mood Tracker")
ws6.sheet_properties.tabColor = "7B1FA2"

title_row(ws6, "MOOD & ENERGY DAILY TRACKER", 7, DARK_PURPLE, size=15)
sub_title(ws6, '"Скажи: О Мой Раб, который преступил против самого себя — не отчаивайся в милости Аллаха"  (39:53)',
          7, LIGHT_PURP, color="4A148C")

m_headers2 = ["Date", "Mood (1-10)", "Energy (1-10)", "3 Благодарности", "Что шло хорошо?", "Что истощило?", "Заметки"]
m_widths3   = [13, 13, 14, 35, 28, 28, 28]
for i, (h, w) in enumerate(zip(m_headers2, m_widths3)):
    c = ws6.cell(row=3, column=i+1, value=h)
    c.font = hf(size=11); c.fill = PURPLE; c.alignment = center
    ws6.column_dimensions[get_column_letter(i+1)].width = w

for d in range(90):
    row = 4 + d
    day = today + timedelta(days=d)
    fill = LIGHT_PURP if d % 2 == 0 else WHITE
    style_range(ws6, row, 1, 7, fill=fill, alignment=left_wrap)
    ws6.cell(row=row, column=1, value=day.strftime("%d.%m.%Y")).font = hf(color="212121", size=10, bold=False)
    ws6.cell(row=row, column=1).alignment = center
    ws6.row_dimensions[row].height = 45


# ══════════════════════════════════════════════════════════════
# SHEET 7 — Dashboard Summary
# ══════════════════════════════════════════════════════════════
ws7 = wb.create_sheet("Dashboard")
ws7.sheet_properties.tabColor = "212121"

title_row(ws7, "PERSONAL GROWTH DASHBOARD", 6, PatternFill("solid", fgColor="212121"), size=16)

sections = [
    ("📊 Habit Tracker",       "Daily Tracker",      "Отмечай 1/0 каждый день. Цель: 70%+",                     DARK_GREEN, LIGHT_GREEN),
    ("📚 Books Tracker",       "Books",              "Записывай книги, следи за прогрессом чтения",              DARK_BLUE,  LIGHT_BLUE),
    ("🧠 Skills Tracker",      "Skills",             "Логируй часы обучения. Цель Малькольма Гладуэлла: 10,000ч", DARK_PURPLE, LIGHT_PURP),
    ("🔄 Weekly Reflection",   "Weekly Reflection",  "Каждое воскресенье: победы, уроки, фокус на след. неделю", DARK_ORANGE, PatternFill("solid", fgColor="FFF3E0")),
    ("🎯 Goals",               "Goals",              "90-дневные цели по 6 сферам жизни",                        DARK_TEAL,  LIGHT_TEAL),
    ("💭 Mood Tracker",        "Mood Tracker",       "Ежедневно: настроение, энергия, благодарность",            DARK_PURPLE, LIGHT_PURP),
]

for i, (title, sheet, desc, fill_dark, fill_light) in enumerate(sections):
    row = 3 + i * 3
    ws7.merge_cells(f"A{row}:B{row}")
    ws7.merge_cells(f"C{row}:F{row}")
    ws7.cell(row=row, column=1, value=title).font      = hf(size=12)
    ws7.cell(row=row, column=1).fill                   = fill_dark
    ws7.cell(row=row, column=1).alignment              = center
    ws7.cell(row=row, column=3, value=desc).font       = hf(color="424242", size=10, bold=False)
    ws7.cell(row=row, column=3).fill                   = fill_light
    ws7.cell(row=row, column=3).alignment              = left_wrap
    ws7.row_dimensions[row].height = 30

ws7.column_dimensions["A"].width = 25
ws7.column_dimensions["B"].width = 5
for c in ["C","D","E","F"]:
    ws7.column_dimensions[c].width = 20

# Motivation block
mr2 = 3 + len(sections) * 3 + 2
ws7.merge_cells(f"A{mr2}:F{mr2}")
ws7.cell(row=mr2, column=1, value="ВАЖНО ПОМНИТЬ:").font = hf(color="1B5E20", size=12)
ws7.cell(row=mr2, column=1).fill = LIGHT_GREEN; ws7.cell(row=mr2, column=1).alignment = center

quotes = [
    "«Аллах не возлагает на человека больше, чем тот может вынести» (2:286)",
    "1% улучшения каждый день = 37x лучше за год (принцип Кайдзен)",
    "«После каждой трудности будет облегчение» (94:6)",
    "Дисциплина сейчас = свобода потом. Лень сейчас = тюрьма потом.",
]
for j, q in enumerate(quotes):
    row = mr2 + 1 + j
    ws7.merge_cells(f"A{row}:F{row}")
    ws7.cell(row=row, column=1, value=q).font = hf(color="424242", size=10, bold=False, italic=True)
    ws7.cell(row=row, column=1).fill = GOLD if j % 2 == 0 else WHITE
    ws7.cell(row=row, column=1).alignment = center
    ws7.row_dimensions[row].height = 22


# ══════════════════════════════════════════════════════════════
# Save
# ══════════════════════════════════════════════════════════════
output_path = r"C:\Users\HP\OneDrive\Desktop\Personal_Planner_1_Percent.xlsx"
wb.save(output_path)
print(f"Planner saved: {output_path}")
print("Sheets: Dashboard | Daily Tracker | Books | Skills | Weekly Reflection | Goals | Mood Tracker")

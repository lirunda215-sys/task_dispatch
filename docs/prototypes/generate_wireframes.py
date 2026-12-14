"""Generate low-fidelity SVG wireframes for the TaskDispatch HTML pages."""

from html import escape
from pathlib import Path


OUT = Path(__file__).resolve().parent

WIDTH, HEIGHT = 1440, 900
WHITE = "#FFFFFF"
BG = "#F8FAFC"
PANEL = "#FFFFFF"
LINE = "#CBD5E1"
SOFT = "#E2E8F0"
INK = "#334155"
MUTED = "#64748B"
DARK = "#101827"
DARK_2 = "#1E293B"
ACCENT = "#4F46E5"
ACCENT_SOFT = "#EEF2FF"
GREEN = "#059669"
AMBER = "#D97706"
RED = "#DC2626"

FONT = "Arial, 'Segoe UI', sans-serif"


def esc(value):
    return escape(str(value))


def t(x, y, value, size=18, fill=INK, weight=400, anchor="start", spacing=None, opacity=None):
    attrs = [
        f'x="{x}"',
        f'y="{y}"',
        f'font-family="{FONT}"',
        f'font-size="{size}"',
        f'font-weight="{weight}"',
        f'fill="{fill}"',
        f'text-anchor="{anchor}"',
    ]
    if spacing is not None:
        attrs.append(f'letter-spacing="{spacing}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    return f'<text {" ".join(attrs)}>{esc(value)}</text>'


def tlines(x, y, values, size=16, fill=MUTED, gap=24, weight=400):
    return "\n".join(
        t(x, y + index * gap, value, size=size, fill=fill, weight=weight)
        for index, value in enumerate(values)
    )


def rect(x, y, w, h, fill=PANEL, stroke=LINE, rx=14, sw=1.5, dash=None, opacity=None):
    attrs = [
        f'x="{x}"',
        f'y="{y}"',
        f'width="{w}"',
        f'height="{h}"',
        f'rx="{rx}"',
        f'fill="{fill}"',
        f'stroke="{stroke}"',
        f'stroke-width="{sw}"',
    ]
    if dash:
        attrs.append(f'stroke-dasharray="{dash}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    return f'<rect {" ".join(attrs)}/>'


def line(x1, y1, x2, y2, stroke=LINE, sw=1.5, dash=None):
    attrs = [
        f'x1="{x1}"',
        f'y1="{y1}"',
        f'x2="{x2}"',
        f'y2="{y2}"',
        f'stroke="{stroke}"',
        f'stroke-width="{sw}"',
    ]
    if dash:
        attrs.append(f'stroke-dasharray="{dash}"')
    return f'<line {" ".join(attrs)}/>'


def circle(cx, cy, r, fill=PANEL, stroke=LINE, sw=1.5):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
    )


def text_lines(x, y, widths, size=12, fill=SOFT, gap=16, height=10, rx=5):
    parts = []
    for index, width in enumerate(widths):
        parts.append(
            rect(x, y + index * gap, width, height, fill=fill, stroke="none", rx=rx, sw=0)
        )
    return "\n".join(parts)


def field(x, y, w, label, placeholder="", h=46):
    return "\n".join(
        [
            t(x, y, label, size=14, fill=INK, weight=600),
            rect(x, y + 12, w, h, fill=WHITE, stroke=LINE, rx=10),
            t(x + 16, y + 12 + h / 2 + 5, placeholder, size=15, fill="#94A3B8"),
        ]
    )


def button(x, y, w, h, label, primary=True, size=15):
    fill = ACCENT if primary else WHITE
    stroke = ACCENT if primary else LINE
    color = WHITE if primary else INK
    return "\n".join(
        [
            rect(x, y, w, h, fill=fill, stroke=stroke, rx=10),
            t(x + w / 2, y + h / 2 + 5, label, size=size, fill=color, weight=600, anchor="middle"),
        ]
    )


def chip(x, y, label, width=74, fill="#F1F5F9", color=INK, dot=None):
    parts = [
        rect(x, y, width, 24, fill=fill, stroke="none", rx=12, sw=0),
        t(x + width / 2, y + 17, label, size=12, fill=color, weight=600, anchor="middle"),
    ]
    if dot:
        parts.insert(1, circle(x + 12, y + 12, 3, fill=dot, stroke="none", sw=0))
        parts[-1] = t(x + width / 2 + 5, y + 17, label, size=12, fill=color, weight=600, anchor="middle")
    return "\n".join(parts)


def badge(x, y, width, label):
    return "\n".join(
        [
            rect(x, y - 19, width, 27, fill="#F8FAFC", stroke=SOFT, rx=13, sw=1, dash="4 4"),
            t(x + width / 2, y, label, size=12, fill=MUTED, anchor="middle", weight=600),
        ]
    )


def logo(x, y, scale=1.0):
    size = 44 * scale
    return "\n".join(
        [
            rect(x, y, size, size, fill=ACCENT, stroke=ACCENT, rx=12 * scale),
            f'<path d="M{x + 11 * scale} {y + 23 * scale} L{x + 19 * scale} {y + 31 * scale} '
            f'L{x + 33 * scale} {y + 15 * scale}" fill="none" stroke="#FFFFFF" '
            f'stroke-width="{3.2 * scale}" stroke-linecap="round" stroke-linejoin="round"/>',
        ]
    )


NAV = [
    ("list", "Мои задачи"),
    ("plus", "Новая задача"),
    ("chart", "Статистика"),
]


def nav_icon(kind, x, y):
    if kind == "list":
        return "\n".join(
            [
                line(x, y - 8, x + 12, y - 8, stroke=MUTED, sw=2),
                line(x, y, x + 12, y, stroke=MUTED, sw=2),
                line(x, y + 8, x + 12, y + 8, stroke=MUTED, sw=2),
            ]
        )
    if kind == "plus":
        return "\n".join(
            [
                rect(x - 2, y - 10, 16, 20, fill="none", stroke=MUTED, rx=4, sw=2),
                line(x + 6, y - 5, x + 6, y + 5, stroke=MUTED, sw=2),
                line(x + 1, y, x + 11, y, stroke=MUTED, sw=2),
            ]
        )
    return "\n".join(
        [
            line(x - 2, y + 10, x + 16, y + 10, stroke=MUTED, sw=2),
            line(x + 3, y + 6, x + 3, y - 2, stroke=MUTED, sw=2),
            line(x + 8, y + 6, x + 8, y - 8, stroke=MUTED, sw=2),
            line(x + 13, y + 6, x + 13, y - 4, stroke=MUTED, sw=2),
        ]
    )


def shell(active="list", crumb="Рабочее пространство / Мои задачи"):
    parts = [
        rect(0, 0, 248, HEIGHT, fill=DARK, stroke="none", rx=0, sw=0),
        logo(26, 28, 0.9),
        t(82, 50, "TaskDispatch", size=20, fill=WHITE, weight=700),
        t(82, 70, "Диспетчеризация задач", size=12, fill="#94A3B8"),
        t(28, 142, "РАБОЧЕЕ ПРОСТРАНСТВО", size=11, fill="#64748B", weight=700, spacing=1.2),
    ]
    for index, (kind, label) in enumerate(NAV):
        y = 168 + index * 54
        is_active = label == active
        if is_active:
            parts.append(rect(14, y - 12, 220, 46, fill=DARK_2, stroke="#334155", rx=10, sw=1))
        parts.append(nav_icon(kind, 28, y + 12))
        parts.append(t(58, y + 17, label, size=16, fill=WHITE if is_active else "#CBD5E1", weight=600))

    parts += [
        rect(20, 700, 208, 108, fill="#172033", stroke="#334155", rx=14),
        t(36, 726, "СОВЕТ НЕДЕЛИ", size=11, fill="#93C5FD", weight=700, spacing=1),
        tlines(
            36,
            752,
            ["Разбивайте крупные задачи", "на подзадачи — так проще", "видеть прогресс."],
            size=12,
            fill="#94A3B8",
            gap=17,
        ),
        circle(42, 846, 17, fill="#F59E0B", stroke="none", sw=0),
        t(42, 852, "Л", size=15, fill=WHITE, weight=700, anchor="middle"),
        t(68, 842, "Ли Жуньда", size=13, fill="#E2E8F0", weight=600),
        t(68, 859, "@li_zhunda", size=11, fill="#94A3B8"),
        rect(194, 831, 28, 30, fill="#172033", stroke="#334155", rx=8),
        t(208, 852, "↪", size=17, fill="#94A3B8", anchor="middle"),
        rect(248, 0, WIDTH - 248, 64, fill=WHITE, stroke="none", rx=0, sw=0),
        line(248, 64, WIDTH, 64, stroke=SOFT, sw=1),
        t(288, 40, crumb, size=14, fill=MUTED),
        rect(1300, 18, 136, 28, fill=WHITE, stroke=LINE, rx=14),
        t(1368, 37, "Сегодня, 14.12.2026", size=12, fill=INK, anchor="middle", weight=600),
    ]
    return "\n".join(parts)


def footer(route_text):
    return "\n".join(
        [
            line(288, 870, WIDTH - 40, 870, stroke=SOFT, sw=1),
            t(288, 890, f"Прототип / 页面原型 · {route_text}", size=11, fill="#94A3B8"),
        ]
    )


def wrap(body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}">\n'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>\n'
        f"{body}\n</svg>\n"
    )


def auth_shell(title, route_text, form_svg):
    parts = [
        rect(0, 0, 620, HEIGHT, fill=DARK, stroke="none", rx=0, sw=0),
        f'<circle cx="520" cy="75" r="210" fill="none" stroke="#1E2D4A" stroke-width="1.5"/>',
        f'<circle cx="40" cy="870" r="270" fill="none" stroke="#1E2D4A" stroke-width="1.5"/>',
        logo(56, 48, 0.95),
        t(114, 72, "TaskDispatch", size=21, fill=WHITE, weight=700),
        t(114, 93, "Система диспетчеризации задач", size=12, fill="#94A3B8"),
        t(56, 286, "ЛИЧНОЕ РАБОЧЕЕ ПРОСТРАНСТВО", size=12, fill="#818CF8", weight=700, spacing=1.4),
        t(56, 355, "Порядок в задачах", size=45, fill=WHITE, weight=700),
        line(58, 378, 120, 378, stroke=WHITE, sw=5),
        t(56, 432, "порядок в делах.", size=45, fill=WHITE, weight=700),
        tlines(
            56,
            478,
            ["Планируйте, распределяйте и контролируйте", "выполнение в одном спокойном интерфейсе."],
            size=16,
            fill="#CBD5E1",
            gap=26,
        ),
    ]
    features = [
        ("01", "Планирование", "Дедлайны, приоритеты и категории"),
        ("02", "Декомпозиция", "Подзадачи и автоматический прогресс"),
        ("03", "Аналитика", "Статистика, история и напоминания"),
    ]
    for index, (num, name, desc) in enumerate(features):
        y = 560 + index * 52
        parts += [
            rect(56, y - 20, 34, 34, fill="#172033", stroke="#334155", rx=8),
            t(73, y + 3, num, size=12, fill="#CBD5E1", weight=700, anchor="middle"),
            t(104, y, name, size=15, fill=WHITE, weight=600),
            t(104, y + 18, desc, size=12, fill="#94A3B8"),
        ]
    parts += [
        t(56, 850, "ПРИк-223", size=12, fill="#64748B", spacing=1.2),
        t(562, 850, "Ли Жуньда · 2026", size=12, fill="#64748B", anchor="end"),
        rect(620, 0, 820, HEIGHT, fill=WHITE, stroke="none", rx=0, sw=0),
        form_svg,
        t(1392, 874, f"Прототип / 页面原型 · {route_text}", size=11, fill="#94A3B8", anchor="end"),
    ]
    return wrap("\n".join(parts))


def login_page():
    form = [
        t(820, 210, "ЛИЧНЫЙ КАБИНЕТ", size=13, fill=ACCENT, weight=700, spacing=1.3),
        t(820, 262, "С возвращением", size=36, fill=DARK, weight=700),
        tlines(
            820,
            300,
            ["Войдите, чтобы продолжить работу над задачами", "и следить за прогрессом."],
            size=15,
            fill=MUTED,
            gap=22,
        ),
        field(820, 372, 440, "Логин", "Введите логин"),
        field(820, 458, 440, "Пароль", "Введите пароль"),
        button(820, 548, 440, 48, "Войти  →"),
        t(1040, 629, "Нет аккаунта?", size=14, fill=MUTED, anchor="end"),
        t(1044, 629, "Создать аккаунт", size=14, fill=ACCENT, weight=700),
        t(1040, 806, "© 2026 TaskDispatch · Учебный проект", size=12, fill="#94A3B8", anchor="middle"),
    ]
    return auth_shell("login", "/login/", "\n".join(form))


def register_page():
    form = [
        t(820, 184, "НОВЫЙ ПРОФИЛЬ", size=13, fill=ACCENT, weight=700, spacing=1.3),
        t(820, 234, "Создайте аккаунт", size=36, fill=DARK, weight=700),
        tlines(
            820,
            272,
            ["Несколько секунд — и у вас появится личное", "пространство для задач."],
            size=15,
            fill=MUTED,
            gap=22,
        ),
        field(820, 332, 440, "Логин", "Например, li_zhunda"),
        field(820, 410, 440, "Отображаемое имя", "Например, Ли Жуньда"),
        field(820, 488, 440, "Пароль", "Не менее 6 символов"),
        field(820, 566, 440, "Повтор пароля", "Повторите пароль"),
        button(820, 652, 440, 48, "Создать аккаунт  →"),
        t(1040, 733, "Уже есть аккаунт?", size=14, fill=MUTED, anchor="end"),
        t(1044, 733, "Войти", size=14, fill=ACCENT, weight=700),
        t(1040, 826, "© 2026 TaskDispatch · Учебный проект", size=12, fill="#94A3B8", anchor="middle"),
    ]
    return auth_shell("register", "/register/", "\n".join(form))


def task_list_page():
    parts = [shell("Мои задачи", "Рабочее пространство / Мои задачи")]
    parts += [
        t(288, 108, "ОБЗОР", size=12, fill=ACCENT, weight=700, spacing=1.3),
        t(288, 151, "Мои задачи", size=34, fill=DARK, weight=700),
        t(288, 180, "Планируйте, распределяйте и контролируйте выполнение в одном месте.", size=14, fill=MUTED),
        button(1164, 114, 236, 46, "+  Новая задача"),
    ]
    cards = [
        ("Всего задач", "10", "задач в рабочем пространстве", "#4F46E5"),
        ("В работе", "6", "новых и в процессе", "#D97706"),
        ("Выполнено", "3", "30,0% от всех задач", GREEN),
        ("Просрочено", "2", "требуют внимания", RED),
    ]
    for index, (label, value, sub, color) in enumerate(cards):
        x = 288 + index * 284
        parts += [
            rect(x, 204, 264, 96, fill=WHITE, stroke=SOFT, rx=14),
            t(x + 18, 232, label, size=13, fill=MUTED),
            t(x + 18, 275, value, size=32, fill=color, weight=700),
            t(x + 86, 274, "", size=10, fill=MUTED),
            t(x + 18, 291, sub, size=10, fill="#94A3B8"),
            circle(x + 236, 231, 13, fill=ACCENT_SOFT, stroke="none", sw=0),
        ]
    parts += [
        rect(288, 316, 1112, 66, fill=WHITE, stroke=SOFT, rx=14),
        rect(304, 331, 246, 36, fill=WHITE, stroke=LINE, rx=9),
        t(320, 354, "Поиск по названию или описанию", size=12, fill="#94A3B8"),
        rect(562, 331, 128, 36, fill=WHITE, stroke=LINE, rx=9),
        t(576, 354, "Все статусы", size=12, fill=INK),
        rect(702, 331, 128, 36, fill=WHITE, stroke=LINE, rx=9),
        t(716, 354, "Все приоритеты", size=12, fill=INK),
        rect(842, 331, 128, 36, fill=WHITE, stroke=LINE, rx=9),
        t(856, 354, "Все категории", size=12, fill=INK),
        rect(982, 331, 144, 36, fill=WHITE, stroke=LINE, rx=9),
        t(996, 354, "Сначала новые", size=12, fill=INK),
        button(1138, 331, 92, 36, "Применить", size=12),
        t(1252, 354, "Сбросить", size=12, fill=MUTED),
        t(288, 415, "Найдено задач: 10", size=13, fill=MUTED),
        t(1400, 415, "Страница 1 из 1", size=13, fill=MUTED, anchor="end"),
    ]
    rows = [
        ("Обновить портфолио", "Новая", "Личное", "28.12.2026, 18:00", "Низкий", 0, "Новая", "#3B82F6"),
        ("Подготовить презентацию к защите", "В работе", "Проекты", "18.12.2026, 15:00", "Средний", 33, "В работе", "#F59E0B"),
        ("Сдать отчёт по практике", "Новая · просрочено", "Учёба", "10.12.2026, 18:00", "Высокий", 0, "Новая", "#3B82F6"),
        ("Сдать лабораторную работу №4", "Выполнена", "Учёба", "08.12.2026, 18:00", "Высокий", 100, "Выполнена", GREEN),
        ("Провести код-ревью проекта", "В работе · просрочено", "Работа", "30.11.2026, 18:00", "Средний", 50, "В работе", "#F59E0B"),
    ]
    y = 432
    for title, status, category, due, priority, progress, chip_label, color in rows:
        chip_x = 310 + int(len(title) * 9.3) + 16
        chip_w = int(len(chip_label) * 7.5 + 28)
        parts += [
            rect(288, y, 1112, 76, fill=WHITE, stroke=SOFT, rx=12),
            rect(288, y + 12, 4, 52, fill=color, stroke="none", rx=2, sw=0),
            t(310, y + 30, title, size=16, fill=DARK, weight=600),
            chip(chip_x, y + 14, chip_label, width=chip_w, fill="#F1F5F9", color=color),
            t(310, y + 55, f"Категория: {category}     Дедлайн: {due}     {priority} приоритет", size=12, fill=MUTED),
        ]
        if "просрочено" in status:
            parts.append(t(chip_x + chip_w + 10, y + 32, "просрочено", size=11, fill=RED, weight=700))
        parts += [
            rect(1096, y + 33, 132, 8, fill="#F1F5F9", stroke="none", rx=4, sw=0),
            rect(1096, y + 33, 132 * progress / 100, 8, fill=ACCENT, stroke="none", rx=4, sw=0),
            t(1282, y + 42, f"{progress}%", size=11, fill=MUTED, anchor="end"),
            circle(1368, y + 38, 15, fill=WHITE, stroke=LINE, sw=1.5),
            t(1368, y + 44, "→", size=17, fill=INK, anchor="middle"),
        ]
        y += 84
    parts.append(footer("/tasks/"))
    return wrap("\n".join(parts))


def task_detail_page():
    parts = [shell("Мои задачи", "Рабочее пространство / Мои задачи / Задача #1")]
    parts += [
        t(288, 102, "← Все задачи", size=13, fill=MUTED),
        chip(288, 118, "В работе", width=82, fill="#FEF3C7", color="#92400E"),
        chip(378, 118, "Высокий приоритет", width=140, fill="#FEE2E2", color="#991B1B"),
        t(288, 176, "Подготовить курсовой проект по Django", size=28, fill=DARK, weight=700),
        t(288, 202, "Создана 08.09.2026, 09:30 · Проекты", size=13, fill=MUTED),
        button(1194, 128, 130, 36, "Редактировать", primary=False, size=12),
        button(1334, 128, 66, 36, "Удалить", primary=False, size=12),
    ]
    # Description card.
    parts += [
        rect(288, 228, 700, 152, fill=WHITE, stroke=SOFT, rx=14),
        t(310, 258, "Описание", size=17, fill=DARK, weight=700),
        tlines(
            310,
            286,
            ["Разработать веб-приложение для диспетчеризации задач:", "модели, REST API, HTML-шаблоны и пояснительную записку."],
            size=13,
            fill=MUTED,
            gap=21,
        ),
        line(310, 326, 966, 326, stroke=SOFT, sw=1),
        t(310, 350, "ДЕДЛАЙН", size=10, fill="#94A3B8", weight=700),
        t(310, 370, "20.12.2026, 18:00", size=13, fill=INK, weight=600),
        t(496, 350, "КАТЕГОРИЯ", size=10, fill="#94A3B8", weight=700),
        t(496, 370, "Проекты", size=13, fill=INK, weight=600),
        t(690, 350, "ЗАВЕРШЕНА", size=10, fill="#94A3B8", weight=700),
        t(690, 370, "—", size=13, fill=INK, weight=600),
    ]
    # Subtasks card.
    parts += [
        rect(288, 394, 700, 248, fill=WHITE, stroke=SOFT, rx=14),
        t(310, 424, "Подзадачи", size=17, fill=DARK, weight=700),
        chip(410, 407, "2/4", width=46, fill="#EEF2FF", color=ACCENT),
        t(966, 424, "Отмечайте шаги по мере выполнения", size=11, fill=MUTED, anchor="end"),
    ]
    subtasks = [
        ("Спроектировать модели приложения", True, "до 05.10.2026, 18:00"),
        ("Реализовать REST API", True, "до 10.11.2026, 18:00"),
        ("Добавить HTML-шаблоны и стили", False, "до 12.12.2026, 18:00"),
        ("Оформить пояснительную записку", False, "до 19.12.2026, 18:00"),
    ]
    for index, (title, done, due) in enumerate(subtasks):
        y = 446 + index * 38
        parts += [
            rect(310, y, 656, 30, fill="#F8FAFC" if not done else "#F8FAFC", stroke=SOFT, rx=8),
            rect(320, y + 7, 16, 16, fill=ACCENT if done else WHITE, stroke=ACCENT if done else LINE, rx=4),
        ]
        if done:
            parts.append(t(328, y + 20, "✓", size=12, fill=WHITE, weight=700, anchor="middle"))
        parts += [
            t(348, y + 20, title, size=12, fill=MUTED if done else INK),
            t(948, y + 20, due, size=10, fill="#94A3B8", anchor="end"),
            t(962, y + 20, "×", size=15, fill="#94A3B8", anchor="end"),
        ]
    parts += [
        rect(310, 604, 398, 28, fill=WHITE, stroke=LINE, rx=8),
        t(324, 623, "Например, собрать результаты тестов", size=11, fill="#94A3B8"),
        rect(718, 604, 148, 28, fill=WHITE, stroke=LINE, rx=8),
        t(732, 623, "дд.мм.гггг --:--", size=11, fill="#94A3B8"),
        button(876, 604, 90, 28, "+ Добавить", size=11),
    ]
    # History card.
    parts += [
        rect(288, 656, 700, 186, fill=WHITE, stroke=SOFT, rx=14),
        t(310, 686, "История изменений", size=17, fill=DARK, weight=700),
        t(966, 686, "4 событий", size=11, fill=MUTED, anchor="end"),
    ]
    hist = [
        ("Смена статуса", "Статус Новая → В работе", "14.12.2026, 15:35", "#F59E0B"),
        ("Изменена", "Приоритет Средний → Высокий", "14.12.2026, 15:35", "#6366F1"),
        ("Изменена", "Описание Разработать веб-приложение…", "14.12.2026, 15:35", "#6366F1"),
    ]
    for index, (kind, desc, at, color) in enumerate(hist):
        y = 714 + index * 38
        parts += [
            circle(320, y - 4, 4, fill=color, stroke="none", sw=0),
            t(338, y, kind, size=12, fill=INK, weight=600),
            t(338, y + 16, desc, size=11, fill=MUTED),
            t(966, y, at, size=10, fill="#94A3B8", anchor="end"),
        ]
    # Right cards.
    parts += [
        rect(1012, 228, 388, 238, fill=WHITE, stroke=SOFT, rx=14),
        t(1034, 258, "Прогресс", size=17, fill=DARK, weight=700),
        circle(1206, 366, 70, fill="none", stroke="#E2E8F0", sw=14),
        f'<path d="M1206 296 A70 70 0 0 1 1206 436" fill="none" stroke="{ACCENT}" '
        f'stroke-width="14" stroke-linecap="round"/>',
        t(1206, 362, "50%", size=30, fill=DARK, weight=700, anchor="middle"),
        t(1206, 386, "выполнено", size=11, fill=MUTED, anchor="middle"),
        t(1034, 452, "2 из 4 подзадач", size=11, fill=MUTED),
        t(1378, 452, "В работе", size=11, fill=MUTED, anchor="end"),
    ]
    parts += [
        rect(1012, 480, 388, 194, fill=WHITE, stroke=SOFT, rx=14),
        t(1034, 510, "Управление статусом", size=17, fill=DARK, weight=700),
        t(1034, 533, "Новый статус", size=11, fill=MUTED),
        rect(1034, 544, 344, 36, fill=WHITE, stroke=LINE, rx=8),
        t(1048, 567, "Выберите новый статус", size=12, fill="#94A3B8"),
        button(1034, 592, 344, 38, "Применить", size=12),
        tlines(
            1034,
            650,
            ["Доступны только корректные переходы.", "Завершить задачу можно, когда все подзадачи выполнены."],
            size=10,
            fill="#94A3B8",
            gap=17,
        ),
    ]
    parts += [
        rect(1012, 688, 388, 154, fill=WHITE, stroke=SOFT, rx=14),
    ]
    props = [("Приоритет", "Высокий"), ("Категория", "Проекты"), ("Создана", "08.09.2026, 09:30"), ("Дедлайн", "20.12.2026, 18:00")]
    for index, (label, value) in enumerate(props):
        y = 718 + index * 32
        parts += [
            t(1034, y, label, size=11, fill=MUTED),
            t(1378, y, value, size=12, fill=INK, weight=600, anchor="end"),
        ]
        if index < len(props) - 1:
            parts.append(line(1034, y + 16, 1378, y + 16, stroke=SOFT, sw=1))
    parts.append(footer("/tasks/<pk>/"))
    return wrap("\n".join(parts))


def task_form_page():
    parts = [shell("Новая задача", "Рабочее пространство / Новая задача")]
    parts += [
        t(288, 102, "← Назад", size=13, fill=MUTED),
        t(288, 136, "ПЛАНИРОВАНИЕ", size=12, fill=ACCENT, weight=700, spacing=1.3),
        t(288, 180, "Новая задача", size=34, fill=DARK, weight=700),
        t(288, 208, "Заполните основную информацию — после создания можно добавить подзадачи.", size=14, fill=MUTED),
        rect(288, 236, 760, 592, fill=WHITE, stroke=SOFT, rx=14),
        field(316, 276, 704, "Наименование *", "Например, подготовить отчёт"),
        field(316, 368, 334, "Категория", "Без категории"),
        field(666, 368, 354, "Приоритет", "Средний"),
        field(316, 460, 704, "Дедлайн", "дд.мм.гггг --:--"),
        t(316, 552, "Описание", size=14, fill=INK, weight=600),
        rect(316, 564, 704, 132, fill=WHITE, stroke=LINE, rx=10),
        t(332, 592, "Что нужно сделать и на что обратить внимание", size=15, fill="#94A3B8"),
        line(316, 714, 1020, 714, stroke=SOFT, sw=1),
        button(814, 734, 100, 38, "Отмена", primary=False, size=13),
        button(928, 734, 168, 38, "Создать задачу", size=13),
    ]
    parts += [
        rect(1088, 236, 312, 204, fill=WHITE, stroke=SOFT, rx=14),
        t(1110, 266, "ПОДСКАЗКА", size=11, fill=ACCENT, weight=700, spacing=1.2),
        t(1110, 296, "Как выбрать дедлайн", size=17, fill=DARK, weight=700),
        tlines(
            1110,
            326,
            ["Указывайте реальное время завершения", "и оставляйте небольшой запас.", "Ближайшие задачи удобно", "отслеживать в списке и напоминаниях."],
            size=12,
            fill=MUTED,
            gap=20,
        ),
        rect(1088, 462, 312, 222, fill=WHITE, stroke=SOFT, rx=14),
        t(1110, 492, "ПРИОРИТЕТЫ", size=11, fill=ACCENT, weight=700, spacing=1.2),
        t(1110, 522, "Что важнее сейчас?", size=17, fill=DARK, weight=700),
        tlines(
            1110,
            552,
            ["Высокий — задачу нельзя", "откладывать. Средний — обычный", "рабочий темп. Низкий — идеи", "и задачи на потом."],
            size=12,
            fill=MUTED,
            gap=20,
        ),
        t(1110, 646, "Прототип: режим редактирования", size=11, fill="#94A3B8"),
        t(1110, 664, "использует ту же форму task_form.html.", size=11, fill="#94A3B8"),
    ]
    parts.append(footer("/tasks/create/ · /tasks/<pk>/edit/"))
    return wrap("\n".join(parts))


def statistics_page():
    parts = [shell("Статистика", "Рабочее пространство / Статистика")]
    parts += [
        t(288, 108, "АНАЛИТИКА", size=12, fill=ACCENT, weight=700, spacing=1.3),
        t(288, 151, "Статистика", size=34, fill=DARK, weight=700),
        t(288, 180, "Следите за динамикой, распределением и результатами работы.", size=14, fill=MUTED),
        rect(288, 204, 1112, 64, fill=WHITE, stroke=SOFT, rx=14),
        t(306, 226, "С ДАТЫ", size=10, fill="#94A3B8", weight=700),
        t(470, 226, "ПО ДАТУ", size=10, fill="#94A3B8", weight=700),
        t(634, 226, "ГРУППИРОВКА", size=10, fill="#94A3B8", weight=700),
        rect(306, 234, 146, 24, fill=WHITE, stroke=LINE, rx=7),
        t(320, 251, "2026-09-01", size=11, fill=INK),
        rect(470, 234, 146, 24, fill=WHITE, stroke=LINE, rx=7),
        t(484, 251, "2026-12-31", size=11, fill=INK),
        rect(634, 234, 146, 24, fill=WHITE, stroke=LINE, rx=7),
        t(648, 251, "По месяцам", size=11, fill=INK),
        button(798, 233, 96, 26, "Показать", size=11),
        t(916, 251, "Сбросить", size=11, fill=MUTED),
    ]
    kpis = [
        ("Всего задач", "10", "за выбранный период", DARK),
        ("В работе", "6", "новых и в процессе", DARK),
        ("Выполнено", "3", "задач завершено", DARK),
        ("Просрочено", "2", "требуют внимания", DARK),
        ("Результативность", "30,0%", "3 из 10 задач", WHITE),
    ]
    for index, (label, value, sub, color) in enumerate(kpis):
        x = 288 + index * 224
        fill = ACCENT if index == 4 else WHITE
        label_color = "#E0E7FF" if index == 4 else MUTED
        sub_color = "#C7D2FE" if index == 4 else "#94A3B8"
        parts += [
            rect(x, 286, 208, 92, fill=fill, stroke=SOFT if index < 4 else ACCENT, rx=14),
            t(x + 16, 312, label, size=12, fill=label_color),
            t(x + 16, 350, value, size=28, fill=color, weight=700),
            t(x + 16, 367, sub, size=10, fill=sub_color),
        ]
    parts += [
        rect(288, 394, 704, 244, fill=WHITE, stroke=SOFT, rx=14),
        t(310, 424, "Динамика создания задач", size=16, fill=DARK, weight=700),
        t(966, 424, "■ Всего   ■ Выполнено", size=10, fill=MUTED, anchor="end"),
        line(318, 602, 966, 602, stroke=SOFT, sw=1),
    ]
    bars = [
        ("сен 2026", 40, 20), ("окт 2026", 50, 0), ("ноя 2026", 60, 30), ("дек 2026", 116, 30),
    ]
    for index, (label, total_h, done_h) in enumerate(bars):
        x = 370 + index * 150
        parts += [
            rect(x, 602 - total_h, 26, total_h, fill="#E2E8F0", stroke="none", rx=4, sw=0),
            rect(x + 32, 602 - done_h, 26, done_h, fill=ACCENT, stroke="none", rx=4, sw=0),
            t(x + 29, 622, label, size=11, fill=MUTED, anchor="middle"),
        ]
    parts += [
        rect(1012, 394, 388, 244, fill=WHITE, stroke=SOFT, rx=14),
        t(1034, 424, "Выполнение", size=16, fill=DARK, weight=700),
        t(1378, 424, "доля завершённых задач", size=10, fill=MUTED, anchor="end"),
        circle(1206, 514, 62, fill="none", stroke="#E2E8F0", sw=14),
        f'<path d="M1206 452 A62 62 0 0 1 1265 536" fill="none" stroke="{ACCENT}" '
        f'stroke-width="14" stroke-linecap="round"/>',
        t(1206, 510, "30,0%", size=28, fill=DARK, weight=700, anchor="middle"),
        t(1206, 532, "выполнено", size=10, fill=MUTED, anchor="middle"),
    ]
    for index, (label, value) in enumerate([("выполнено", "3"), ("в работе", "6"), ("отменено", "1")]):
        x = 1040 + index * 112
        parts += [
            t(x + 42, 602, value, size=22, fill=DARK, weight=700, anchor="middle"),
            t(x + 42, 620, label, size=10, fill=MUTED, anchor="middle"),
        ]
    parts += [
        rect(288, 654, 356, 190, fill=WHITE, stroke=SOFT, rx=14),
        t(310, 684, "По статусам", size=15, fill=DARK, weight=700),
    ]
    statuses = [("Новые", 30, "#3B82F6"), ("В работе", 30, "#F59E0B"), ("Выполнены", 30, "#10B981"), ("Отменены", 10, "#94A3B8")]
    for index, (label, percentage, color) in enumerate(statuses):
        y = 712 + index * 30
        parts += [
            t(310, y, label, size=11, fill=INK),
            t(622, y, f"{percentage}%", size=11, fill=MUTED, anchor="end"),
            rect(310, y + 8, 312, 6, fill="#F1F5F9", stroke="none", rx=3, sw=0),
            rect(310, y + 8, 312 * percentage / 100, 6, fill=color, stroke="none", rx=3, sw=0),
        ]
    parts += [
        rect(660, 654, 356, 190, fill=WHITE, stroke=SOFT, rx=14),
        t(682, 684, "По приоритетам", size=15, fill=DARK, weight=700),
    ]
    priorities = [("Высокий", 30, "#EF4444"), ("Средний", 40, "#F59E0B"), ("Низкий", 30, "#38BDF8")]
    for index, (label, percentage, color) in enumerate(priorities):
        y = 720 + index * 38
        parts += [
            t(682, y, label, size=11, fill=INK),
            t(994, y, f"{percentage}%", size=11, fill=MUTED, anchor="end"),
            rect(682, y + 8, 312, 6, fill="#F1F5F9", stroke="none", rx=3, sw=0),
            rect(682, y + 8, 312 * percentage / 100, 6, fill=color, stroke="none", rx=3, sw=0),
        ]
    parts += [
        rect(1032, 654, 368, 190, fill=WHITE, stroke=SOFT, rx=14),
        t(1054, 684, "По категориям", size=15, fill=DARK, weight=700),
        t(1378, 684, "4 направлений", size=10, fill=MUTED, anchor="end"),
    ]
    cats = [("Учёба", 30), ("Проекты", 30), ("Работа", 20), ("Личное", 20)]
    for index, (label, percentage) in enumerate(cats):
        y = 718 + index * 28
        parts += [
            t(1054, y, label, size=11, fill=INK),
            t(1378, y, f"{percentage}%", size=11, fill=MUTED, anchor="end"),
            rect(1054, y + 8, 324, 5, fill="#F1F5F9", stroke="none", rx=2, sw=0),
            rect(1054, y + 8, 324 * percentage / 100, 5, fill=ACCENT, stroke="none", rx=2, sw=0),
        ]
    parts.append(footer("/tasks/statistics/"))
    return wrap("\n".join(parts))


def main():
    pages = {
        "01-login.svg": login_page(),
        "02-register.svg": register_page(),
        "03-task-list.svg": task_list_page(),
        "04-task-detail.svg": task_detail_page(),
        "05-task-form.svg": task_form_page(),
        "06-statistics.svg": statistics_page(),
    }
    OUT.mkdir(exist_ok=True)
    for name, svg in pages.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(OUT / name)


if __name__ == "__main__":
    main()

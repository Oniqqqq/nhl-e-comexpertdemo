#!/usr/bin/env python3
"""Преобразование реплики powersheds.com в прототип ГК «НХЛ».

Читает index.orig.html (нетронутый слепок), применяет все замены,
пишет index.html. Идемпотентен: перезапуск всегда стартует с оригинала.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
SRC = os.path.join(SITE, "index.orig.html")
DST = os.path.join(SITE, "index.html")

GK = "https://gk-nhl.ru"

html = open(SRC, encoding="utf-8").read()
_checks = []


def check(name, cond):
    _checks.append((name, cond))
    if not cond:
        print(f"FAIL: {name}", file=sys.stderr)


def replace_once(old, new, name):
    global html
    n = html.count(old)
    check(f"{name} (found {n}, want 1)", n == 1)
    html = html.replace(old, new, 1)


def replace_span(start_marker, end_marker, new, name, start_at=0, keep_end=False):
    """Заменяет фрагмент от start_marker до end_marker (включительно)."""
    global html
    i = html.find(start_marker, start_at)
    check(f"{name}: start", i >= 0)
    if i < 0:
        return -1
    j = html.find(end_marker, i + len(start_marker))
    check(f"{name}: end", j >= 0)
    if j < 0:
        return -1
    j_end = j if keep_end else j + len(end_marker)
    html = html[:i] + new + html[j_end:]
    return i + len(new)


def cut_div_block(anchor, name, back_tag="<div"):
    """Удаляет сбалансированный div-блок, содержащий anchor (первое вхождение)."""
    global html
    i = html.find(anchor)
    check(f"{name}: anchor", i >= 0)
    if i < 0:
        return
    start = html.rfind(back_tag, 0, i)
    depth = 0
    for m in re.finditer(r"<div\b|</div>", html[start:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            end = start + m.end()
            html = html[:start] + html[end:]
            return
    check(f"{name}: balance", False)


def balanced_block(pos_anchor, open_re=r"<div\b", close_re=r"</div>", back_tag="<div"):
    """Возвращает (start, end) сбалансированного блока, содержащего anchor pos."""
    start = html.rfind(back_tag, 0, pos_anchor)
    depth = 0
    for m in re.finditer(f"{open_re}|{close_re}", html[start:]):
        if re.match(open_re, m.group(0)):
            depth += 1
        else:
            depth -= 1
        if depth == 0:
            return start, start + m.end()
    return start, -1


# ============================================================
# 1. HEAD: язык, мета, título, без GTM и hreflang
# ============================================================
replace_once('<html xmlns="http://www.w3.org/1999/xhtml" lang="en">',
             '<html xmlns="http://www.w3.org/1999/xhtml" lang="ru">', "html lang")

replace_span(
    "<title>", "</title>",
    "<title>ГК «НХЛ» — оборудование и ингредиенты для пищевой промышленности</title>",
    "title",
)

replace_span(
    '<meta name="description"', '/>',
    '<meta name="description" content="Группа компаний «НХЛ»: хлебопекарное, мясоперерабатывающее и упаковочное оборудование, пищевые ингредиенты, запчасти и сервис. 30 лет опыта, 5 000 успешных проектов." />',
    "meta description",
)

replace_once('<link href="/" rel="canonical" />',
             '<link href="https://gk-nhl.ru/" rel="canonical" />', "canonical")
replace_once('<meta property="og:url" content="https://www.powersheds.com/" />',
             '<meta property="og:url" content="https://gk-nhl.ru/" />', "og:url")

# hreflang-альтернативы не нужны
html = re.sub(r'<link rel="alternate"[^>]*/>', "", html)

# GTM head-скрипт
replace_span("<script>", "</script>", "", "GTM script")

# preconnect typekit больше не нужен
html = re.sub(r'<link rel="preconnect" href="use\.typekit\.net/"[^>]*/>', "", html)

# Кастомные стили НХЛ
replace_once('<link rel="stylesheet" href="/assets/css/fonts.css" />',
             '<link rel="stylesheet" href="/assets/css/fonts.css" />\n<link rel="stylesheet" href="/assets/css/nhl.css" />',
             "nhl.css link")

# ============================================================
# 2. Cookie-баннер CookieYes — удалить целиком
# ============================================================
i = html.find('<div class="cky-overlay')
check("cookie banner start", i >= 0)
if i >= 0:
    # найти конец последнего верхнеуровневого cky-блока
    seg = html[i:]
    depth = 0
    end = None
    for m in re.finditer(r"<div\b|</div>", seg):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            nxt = seg[m.end():m.end() + 80]
            if "cky" not in nxt:
                end = i + m.end()
                break
    check("cookie banner end", end is not None)
    if end:
        html = html[:i] + html[end:]

# ============================================================
# 3. Промо-бар: финансовые решения
# ============================================================
replace_span(
    "<p><strong>0% interest </strong>", "</p>",
    '<p><strong>Рассрочка за счёт компании</strong> и лизинговые программы. '
    f'<a class="font-bold text-current underline transition-opacity duration-200 hover:opacity-60" href="{GK}/service/finance/">Подробнее</a></p>',
    "promo bar",
)

# ============================================================
# 4. Кнопка выбора локации (флаг GB) — удалить
# ============================================================
i = html.find("Change site location:")
check("GB button anchor", i >= 0)
if i >= 0:
    start = html.rfind("<button", 0, i)
    end = html.find("</button>", i) + len("</button>")
    html = html[:start] + html[end:]

# ============================================================
# 5. Шапка: постоянно тёмная + логотип НХЛ
# ============================================================
STICKY_OLD = 'data-state="not-scrolled" class="data-[state=not-scrolled]:theme-dark data-[state=not-scrolled]:hover:theme-light md:[-60px] mb-[-55px] border-white/10 bg-transparent hover:bg-background data-[state=not-scrolled]:bg-transparent data-[state=scrolled]:bg-background data-[state=not-scrolled]:hover:bg-background md:mb-[-65px] transition-all data-[visibility=hidden]:-translate-y-full group/header sticky top-0 z-40 w-full border-b text-foreground" data-visibility="show"'
STICKY_NEW = 'data-state="not-scrolled" class="theme-dark md:[-60px] mb-[-55px] border-white/10 bg-transparent hover:bg-background data-[state=not-scrolled]:bg-transparent data-[state=scrolled]:bg-background md:mb-[-65px] transition-all data-[visibility=hidden]:-translate-y-full group/header sticky top-0 z-40 w-full border-b text-foreground" data-visibility="show" data-nhl-header'
replace_once(STICKY_OLD, STICKY_NEW, "sticky header classes")

# Логотип
i = html.find('<span class="sr-only">Powersheds</span>')
check("logo anchor", i >= 0)
if i >= 0:
    img_start = html.find("<img", i)
    img_end = html.find("/>", img_start) + 2
    new_img = ('<img alt="ГК «НХЛ» — на главную" loading="eager" decoding="async" '
               'src="/assets/images/nhl/mini.svg" class="lg:mb-1.5 xl:mb-2" style="width: 100%;" />')
    html = html[:img_start] + new_img + html[img_end:]
    html = html.replace('<span class="sr-only">Powersheds</span>',
                        '<span class="sr-only">ГК «НХЛ» — на главную</span>', 1)

# ============================================================
# 6. Навигация: два <ul> + панели дропдаунов
# ============================================================
NAV_BTN_CLS = ("group flex items-center text-xs text-center font-medium px-2 py-1 rounded-full "
               "transition-opacity hover:opacity-40 data-[state=open]:opacity-40 h-16 text-primary")

MENUS = {
    "equip": ("Оборудование", [
        ("Хлебопекарное и кондитерское", "Печи, тестомесы, линии", f"{GK}/equipment/khlebopekarnoe-i-konditerskoe/"),
        ("Для мясопереработки", "Куттеры, волчки, термокамеры", f"{GK}/equipment/dlya-myasopererabotki/"),
        ("Упаковочное", "Термоформеры, этикетировка", f"{GK}/equipment/upakovochnoe/"),
        ("Для ритейла и HoReCa", "Пекарни в магазинах, кафе", f"{GK}/departament-riteyla-i-horeca/"),
        ("Собственное производство", "Сделано в ГК «НХЛ»", f"{GK}/company/own-production/"),
        ("Быстрая поставка", "Со склада — без ожидания", f"{GK}/bystraya-postavka/dlya-khlebopecheniya/"),
    ]),
    "ingred": ("Ингредиенты", [
        ("Для хлебной и кондитерской продукции", "Смеси, улучшители, начинки", f"{GK}/ingredients/dlya-khlebnoy-i-konditerskoy-produktsii/"),
        ("Для мороженого", "Основы и наполнители", f"{GK}/ingredients/dlya-morozhenogo/"),
        ("Для мясной и рыбной продукции", "Комплексные добавки, рассолы", f"{GK}/ingredients/dlya-myasnoy-produktsii/"),
        ("Собственного производства", "Ингредиенты ГК «НХЛ»", f"{GK}/ingredients/dlya-khlebnoy-i-konditerskoy-produktsii/ingredienty-sobstvennogo-proizvodstva-gk-nkhl/"),
    ]),
    "parts": ("Запчасти", [
        ("Для хлебопекарного оборудования", "Оригинал и аналоги", f"{GK}/spare-parts/dlya_khlebopekarnogo_oborudovaniya/"),
        ("Для мясоперерабатывающего", "Ножи, решётки, комплектующие", f"{GK}/spare-parts/dlya_myasopererabatyvayushchego_oborudovaniya/"),
        ("Для упаковочного", "Плёнки, ленты, узлы", f"{GK}/spare-parts/dlya_upakovochnogo/"),
        ("Для ритейла и HoReCa", "Расходники и детали", f"{GK}/spare-parts/dlya_riteyla_i_horeca/"),
        ("Собственного производства", "Полотна для ленточных пил", f"{GK}/company/own-production/polotna-dlya-lentochnykh-pil/"),
        ("Производственный инвентарь", "Формы, лотки, тележки", f"{GK}/inventory/dlya-khlebopecheniya/"),
    ]),
    "solutions": ("Готовые решения", [
        ("Для хлебопекарной отрасли", "Пекарни и хлебозаводы под ключ", f"{GK}/gotovye-resheniya/dlya-khlebopekarnoy-otrasli/"),
        ("Для мясоперерабатывающей отрасли", "Цеха переработки под ключ", f"{GK}/gotovye-resheniya/dlya-myasopererabatyvayushchey-otrasli/"),
    ]),
    "services": ("Услуги", [
        ("Проектирование", "Производства с нуля", f"{GK}/service/design/"),
        ("Технический сервис", "ПНР, ТО, ремонт", f"{GK}/service/technical-service/"),
        ("Технологический сервис", "Технологи и рецептуры", f"{GK}/uslugi-tehnologov/technological-service/"),
        ("Мастер-классы", "Обучение персонала", f"{GK}/uslugi-tehnologov/master-klassy/"),
        ("Вызов технолога", "Выезд на производство", f"{GK}/uslugi-tehnologov/vyzov-tekhnologa/"),
        ("Финансовые решения", "Рассрочка и лизинг", f"{GK}/service/finance/"),
    ]),
    "events": ("События", [
        ("Новости компании", "Что нового в ГК «НХЛ»", f"{GK}/events/news/"),
        ("Анонсы", "Выставки и семинары", f"{GK}/events/announce/"),
        ("Календарь событий", "Планируйте визит", f"{GK}/events/calendar/"),
        ("Акции «Спешите купить»", "Спецпредложения склада", f"{GK}/events/stocks/"),
    ]),
    "company": ("Компания", [
        ("Группа компаний «НХЛ»", "Кто мы и что делаем", f"{GK}/company/nhl/"),
        ("История компании", "30 лет с 1995 года", f"{GK}/company/history/"),
        ("Экспертное мнение", "Статьи и советы технологов", f"{GK}/company/ekspertnoe-mnenie/"),
        ("Собственное производство", "Оборудование и ингредиенты", f"{GK}/company/own-production/"),
        ("Работа в НХЛ", "Вакансии", f"{GK}/company/job/"),
        ("Реквизиты компании", "ООО «НХ-Логистик»", f"{GK}/company/rekvizity/"),
    ]),
}


def nav_li(key, label):
    return (f'<li class="group/navigationMenuItem">'
            f'<button data-nhl-nav="{key}" data-state="closed" aria-expanded="false" '
            f'class="{NAV_BTN_CLS}" type="button">{label}</button></li>')


UL_OPEN = '<ul data-orientation="horizontal" class="group flex flex-1 list-none items-center justify-center" dir="ltr">'

nav1_items = "".join(nav_li(k, MENUS[k][0]) for k in ["equip", "ingred", "parts", "solutions", "services", "events"])
nav1 = (UL_OPEN + '<span class="sr-only">Каталог</span>' + nav1_items + "</ul>")

nav2_items = nav_li("company", MENUS["company"][0]) + (
    '<li class="group/navigationMenuItem">'
    f'<a href="{GK}/contacts/maps/" class="{NAV_BTN_CLS}">Контакты</a></li>'
)
nav2 = (UL_OPEN + '<span class="sr-only">Компания</span>' + nav2_items + "</ul>")

# первый ul (Shop)
i = html.find('<span class="sr-only">Shop</span>')
check("nav shop anchor", i >= 0)
if i >= 0:
    ul_start = html.rfind("<ul", 0, i)
    ul_end = html.find("</ul>", i) + len("</ul>")
    html = html[:ul_start] + nav1 + html[ul_end:]

# второй ul (More)
i = html.find('<span class="sr-only">More</span>')
check("nav more anchor", i >= 0)
if i >= 0:
    ul_start = html.rfind("<ul", 0, i)
    ul_end = html.find("</ul>", i) + len("</ul>")
    html = html[:ul_start] + nav2 + html[ul_end:]

# Панели дропдаунов во viewport
panels = []
for key, (label, links) in MENUS.items():
    cards = "".join(
        f'<a href="{href}" class="no-underline rounded-theme p-primary-1/2 transition-[background] hover:bg-foreground/10">'
        f'<span class="block text-sm font-medium">{title}</span>'
        f'<span class="block text-xs opacity-80 pt-1">{desc}</span></a>'
        for title, desc, href in links
    )
    cols = "grid-cols-2 md:grid-cols-3" if len(links) > 2 else "grid-cols-2"
    panels.append(
        f'<div data-nhl-menu="{key}" class="hidden border-b border-white/10 bg-background text-foreground shadow-lg">'
        f'<div class="pl-primary-1/2 pr-primary-1/2 pt-primary-1/2 pb-primary-1/2">'
        f'<div class="grid {cols} gap-primary-1/4">{cards}</div></div></div>'
    )

VIEWPORT_OLD = '<div class="absolute left-0 right-0 top-full justify-center"></div>'
VIEWPORT_NEW = ('<div class="absolute left-0 right-0 top-full justify-center" data-nhl-viewport>'
                + "".join(panels) + "</div>")
replace_once(VIEWPORT_OLD, VIEWPORT_NEW, "nav viewport")

# ============================================================
# 7. Поиск, аккаунт → телефон, корзину убрать
# ============================================================
i = html.find(">Search Powersheds</span>")
check("search anchor", i >= 0)
if i >= 0:
    btn_start = html.rfind("<button", 0, i)
    btn_end = html.find("</button>", i) + len("</button>")
    btn = html[btn_start:btn_end]
    btn = btn.replace("Search Powersheds", "Поиск по каталогу")
    btn = btn.replace("<button ", f'<a href="{GK}/search/" ', 1).replace('type="button" ', "", 1)
    btn = btn[: btn.rfind("</button>")] + "</a>"
    html = html[:btn_start] + btn + html[btn_end:]

PHONE_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" '
             'stroke="currentColor" aria-hidden="true" class="h-6 w-6">'
             '<path stroke-linecap="round" stroke-linejoin="round" d="M2.25 6.75c0 8.284 6.716 15 15 15h2.25a2.25 '
             '2.25 0 0 0 2.25-2.25v-1.372c0-.516-.351-.966-.852-1.091l-4.423-1.106c-.44-.11-.902.055-1.173.417l-.97 '
             '1.293c-.282.376-.769.542-1.21.38a12.035 12.035 0 0 1-7.143-7.143c-.162-.441.004-.928.38-1.21l1.293-.97c'
             '.363-.271.527-.734.417-1.173L6.963 3.102a1.125 1.125 0 0 0-1.091-.852H4.5A2.25 2.25 0 0 0 2.25 4.5v2.25Z"/></svg>')

i = html.find('<span class="sr-only">Account</span>')
check("account anchor", i >= 0)
if i >= 0:
    a_start = html.rfind("<a", 0, i)
    a_end = html.find("</a>", i) + len("</a>")
    new_a = ('<a class="block rounded-full p-2 font-medium transition-[background] hover:bg-foreground/10" '
             'href="tel:+78312883884" title="+7 831 2-883-884">'
             '<span class="sr-only">Позвонить: +7 831 2-883-884</span>' + PHONE_SVG + "</a>")
    html = html[:a_start] + new_a + html[a_end:]

# корзина: кнопка сразу после блока с телефоном (aria-controls="radix-:rj:")
i = html.find('aria-controls="radix-:rj:"')
check("basket anchor", i >= 0)
if i >= 0:
    btn_start = html.rfind("<button", 0, i)
    btn_end = html.find("</button>", i) + len("</button>")
    html = html[:btn_start] + html[btn_end:]


# ============================================================
# 8. HERO: 6 слайдов по департаментам + кнопки-иконки
# ============================================================
def find_div_block(start):
    """start указывает на '<div'; возвращает конец сбалансированного блока."""
    depth = 0
    for m in re.finditer(r"<div\b|</div>", html[start:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            return start + m.end()
    return -1


ICONS = {
    "bread": '<path stroke-linecap="round" stroke-linejoin="round" d="M4 11c0-3.3 3.6-5.5 8-5.5s8 2.2 8 5.5v5.5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V11Z"/><path stroke-linecap="round" stroke-linejoin="round" d="M8.5 9.5v3M12 9v3M15.5 9.5v3"/>',
    "meat": '<rect x="3" y="6.5" width="18" height="11" rx="5.5" stroke-linecap="round"/><circle cx="14.5" cy="12" r="2.2"/>',
    "upak": '<path stroke-linecap="round" stroke-linejoin="round" d="M21 8.2 12 3 3 8.2v7.6L12 21l9-5.2V8.2Z"/><path stroke-linecap="round" stroke-linejoin="round" d="M3 8.2l9 5.2 9-5.2M12 13.4V21"/>',
    "horeca": '<path stroke-linecap="round" stroke-linejoin="round" d="M17 9h1a3.5 3.5 0 1 1 0 7h-1M3 9h14v5a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9Z"/><path stroke-linecap="round" stroke-linejoin="round" d="M7 5.5V4M11 5.5V4"/>',
    "ingred": '<path stroke-linecap="round" stroke-linejoin="round" d="M10 2.5v5.5L4.7 18.5A2 2 0 0 0 6.5 21h11a2 2 0 0 0 1.8-2.5L14 8V2.5M8.7 2.5h6.6M7 15.5h10"/>',
}

HERO_SLIDES = [
    {
        "key": "bread", "img": "/assets/images/nhl/custom/slide-1.png",
        "tag": "Хлебопекарное оборудование · ТОП-3 поставщик в России",
        "h2": "Оснащаем пекарни и хлебозаводы с 1995 года.",
        "cta": "Смотреть каталог", "href": f"{GK}/equipment/khlebopekarnoe-i-konditerskoe/",
        "label": "Хлебопекарное оборудование",
    },
    {
        "key": "meat", "img": "/assets/images/nhl/custom/slide-2.png",
        "tag": "Мясопереработка · 2 000 реализованных проектов",
        "h2": "Мясные цеха под ключ: от проекта до запуска.",
        "cta": "Смотреть каталог", "href": f"{GK}/equipment/dlya-myasopererabotki/",
        "label": "Мясоперерабатывающее оборудование",
    },
    {
        "key": "upak", "img": "/assets/images/nhl/custom/slide-3.png",
        "tag": "Упаковочное оборудование · 1 000 проектов",
        "h2": "Линии фасовки, упаковки и маркировки под ваш продукт.",
        "cta": "Смотреть каталог", "href": f"{GK}/equipment/upakovochnoe/",
        "label": "Упаковочное оборудование",
    },
    {
        "key": "horeca", "img": "/assets/images/nhl/dept-horeca.jpg",
        "tag": "Ритейл и HoReCa · европейский опыт",
        "h2": "Вкусное оборудование для вкусного бизнеса.",
        "cta": "Подробнее", "href": f"{GK}/departament-riteyla-i-horeca/",
        "label": "Ритейл и HoReCa",
    },
    {
        "key": "ingred", "img": "/assets/images/nhl/dept-ingred.jpg",
        "tag": "Пищевые ингредиенты · 3 000 наименований",
        "h2": "Проверенные ингредиенты для стабильной рецептуры.",
        "cta": "Смотреть каталог", "href": f"{GK}/ingredients/",
        "label": "Пищевые ингредиенты",
    },
]

c_anchor = html.find('<div class="embla__container grid max-h-[93svh]')
check("hero container", c_anchor >= 0)
if c_anchor >= 0:
    c_tag_end = html.find(">", c_anchor) + 1
    c_end = find_div_block(c_anchor)
    inner = html[c_tag_end:c_end - len("</div>")]

    # три исходных слайда
    slide_starts = [m.start() for m in re.finditer(r'<div class="embla-slide', inner)]
    check("hero: 3 slides", len(slide_starts) == 3)
    blocks = []
    for s in slide_starts:
        depth = 0
        for m in re.finditer(r"<div\b|</div>", inner[s:]):
            depth += 1 if m.group(0) == "<div" else -1
            if depth == 0:
                blocks.append(inner[s:s + m.end()])
                break
    tpl_photo, _, tpl_brand = blocks

    # шаблон фото-слайда: чистим от <source>, srcset, спиннера
    tpl_photo = re.sub(r"<source[^>]*/>", "", tpl_photo)
    tpl_photo = re.sub(r'srcset="[^"]*"\s*', "", tpl_photo)
    tpl_photo = re.sub(r'sizes="[^"]*"\s*', "", tpl_photo)
    spin = tpl_photo.find('rounded-full absolute bottom-24')
    if spin > 0:
        d_start = tpl_photo.rfind("<div", 0, spin)
        depth = 0
        for m in re.finditer(r"<div\b|</div>", tpl_photo[d_start:]):
            depth += 1 if m.group(0) == "<div" else -1
            if depth == 0:
                tpl_photo = tpl_photo[:d_start] + tpl_photo[d_start + m.end():]
                break
    # маркеры анимаций
    tpl_photo = tpl_photo.replace(
        '<span class="inline-block" style="opacity: 0; transform: translateY(-20px);">',
        '<span class="inline-block" data-nhl-tagline style="opacity: 0; transform: translateY(-20px);">', 1)
    tpl_photo = tpl_photo.replace(
        '<div class="mt-primary flex flex-wrap gap-primary" style="opacity: 0; transform: translateY(40px);">',
        '<div class="mt-primary flex flex-wrap gap-primary" data-nhl-cta style="opacity: 0; transform: translateY(40px);">', 1)

    def make_photo_slide(cfg):
        s = tpl_photo
        # фото
        s = re.sub(r'(<img [^>]*?)src="[^"]*"', r'\1src="' + cfg["img"] + '"', s, count=1)
        # тэглайн
        s = s.replace(">ADAPTABLE. DURABLE. AWARD-WINNING.<", ">" + cfg["tag"] + "<", 1)
        # заголовок: заменить весь div.relative.z-0 внутри h2
        h2_i = s.find("<h2>")
        h2_j = s.find("</h2>", h2_i)
        s = (s[:h2_i] + '<h2><div class="relative z-0" data-nhl-words>' + cfg["h2"] + "</div></h2>" + s[h2_j + 5:])
        # CTA
        s = re.sub(r'(<a class="group/button[^>]*?)href="[^"]*"', r'\1href="' + cfg["href"] + '"', s, count=1)
        s = s.replace(">Shop Garden Sheds</a>", ">" + cfg["cta"] + "</a>", 1)
        return s

    new_slides = "".join(make_photo_slide(c) for c in HERO_SLIDES)


    # заголовки слайдов заморожены на родителе .prose — размораживаем
    new_slides = new_slides.replace('" style="opacity: 0;"><h2>', '"><h2>')
    new_slides = new_slides.replace('" style="opacity: 0;"><h1>', '"><h1>')
    new_container = (html[c_anchor:c_tag_end].replace("translate3d(-1351px, 0px, 0px)", "translate3d(0px, 0px, 0px)")
                     + new_slides + "</div>")
    html = html[:c_anchor] + new_container + html[c_end:]

# кнопки-иконки вместо стрелок
ctrl_anchor = html.find('<div class="relative flex flex-col justify-center overflow-hidden rounded-full">')
check("hero controls", ctrl_anchor >= 0)
if ctrl_anchor >= 0:
    ctrl_end = find_div_block(ctrl_anchor)
    all_slides = HERO_SLIDES
    btns = "".join(
        f'<button type="button" data-nhl-slide-to="{n}" aria-label="{c["label"]}" title="{c["label"]}" '
        f'class="relative h-[40px] w-[40px] hover:bg-primary hover:text-primary-foreground text-center transition-all">'
        f'<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" '
        f'aria-hidden="true" class="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 h-4 w-4 md:h-5 md:w-5 block">'
        f'{ICONS[c["key"]]}</svg></button>'
        for n, c in enumerate(all_slides)
    )
    html = (html[:ctrl_anchor]
            + '<div class="relative flex flex-col justify-center overflow-hidden rounded-full" data-nhl-hero-nav>'
            + btns + "</div>" + html[ctrl_end:])

# ============================================================
# 9. Trustpilot-полоса под hero → бейдж Яндекс-рейтинга
# ============================================================
tp_i = html.find('<div class="trustpilot-widget"')
check("hero trustpilot", tp_i >= 0)
if tp_i >= 0:
    tp_end = find_div_block(tp_i)
    badge = ('<div class="flex items-center gap-primary-1/4 text-xs" style="height:24px;color:#ffffff;text-shadow:0 1px 4px rgba(0,0,0,0.7);">'
             '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#FFD700" class="h-4 w-4" style="filter:drop-shadow(0 1px 3px rgba(0,0,0,0.5))">'
             '<path d="M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8-6.1-3.4-6.1 3.4 1.4-6.8L2.2 9.1l6.9-.8z"/></svg>'
             '<span class="font-medium" style="color:#FFD700;">4,5 — оценка в Яндексе</span>'
             '<span style="color:#ffffff;opacity:0.95;">— отзывы клиентов ГК «НХЛ»</span></div>')
    html = html[:tp_i] + badge + html[tp_end:]

# ============================================================
# 10. Бегущая строка фактов (CSS-marquee)
# ============================================================
TICKER_ITEMS = [
    "Более 30 лет на рынке",
    "ТОП-3 поставщик хлебопекарного оборудования",
    "5 000 успешных проектов",
    "5 сервисных центров",
    "8 городов присутствия",
    "3 000 позиций на складе",
    "Собственное производство",
    "Лизинг и рассрочка",
]
TICK_ICON = ('<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" '
             'stroke="currentColor" style="width:1em;height:1em;font-size:16px">'
             '<path stroke-linecap="round" stroke-linejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z"/></svg>')

tick_anchor = html.find('<div class="group flex [gap:var(--gap)] flex-row [--duration:100s] [--gap:4rem]">')
check("ticker", tick_anchor >= 0)
if tick_anchor >= 0:
    tick_end = find_div_block(tick_anchor)
    row = "".join(
        f'<div class="flex shrink-0 items-center gap-primary-1/2">'
        f'<span class="h-4 w-4 [&>svg]:!h-full [&>svg]:!w-full">{TICK_ICON}</span>'
        f'<span class="mt-1">{t}</span></div>'
        for t in TICKER_ITEMS
    )
    copies = "".join(
        f'<div class="flex shrink-0 justify-around [gap:var(--gap)] flex-row motion-safe:animate-marquee">{row}</div>'
        for _ in range(4)
    )
    html = (html[:tick_anchor]
            + '<div class="group flex [gap:var(--gap)] flex-row [--duration:100s] [--gap:4rem]">'
            + copies + "</div>" + html[tick_end:])

# ============================================================
# 11. Манифест (закрашивание по скроллу) + CTA «О компании»
# ============================================================
MANIFEST_TEXT = ("Мы сделали оснащение пищевых производств экспертно простым. Проектирование, "
                 "оборудование, ингредиенты, запчасти и сервис — из одних рук. За 30 лет мы прошли путь "
                 "от пяти сотрудников до группы компаний и 5 000 реализованных проектов… "
                 "Это просто. Но за этим стоит целая команда.")

m_i = html.find("ve made choosing")
check("manifest anchor", m_i >= 0)
if m_i >= 0:
    z_start = html.rfind('<div class="relative z-0">', 0, m_i)
    z_end = find_div_block(z_start)
    html = (html[:z_start]
            + '<div class="relative z-0" data-nhl-fill>' + MANIFEST_TEXT + "</div>"
            + html[z_end:])

i = html.find(">Our Story<")
check("our story cta", i >= 0)
if i >= 0:
    a_start = html.rfind("<a ", 0, i)
    a_tag_end = html.find(">", a_start)
    a_tag = html[a_start:a_tag_end]
    a_tag = re.sub(r'href="[^"]*"', f'href="{GK}/company/nhl/"', a_tag)
    html = html[:a_start] + a_tag + html[a_tag_end:]
    html = html.replace(">Our Story<", ">О компании<", 1)

# ============================================================
# 12. Карточки APEX/PENT → Сервис / Ингредиенты
# ============================================================
i = html.find(">APEX</span>")
check("apex card", i >= 0)
if i >= 0:
    html = html.replace(">APEX</span>", ">Сервис и услуги</span>", 1)
    html = html.replace(
        "Traditional shape with modern features that’ll last you years.  ",
        "Технический и технологический сервис, который всегда рядом.", 1)
    html = html.replace('href="/discover-apex"', f'href="{GK}/service/technical-service/"')
    html = html.replace(">Discover Apex<", ">Технический сервис<", 1)
    html = html.replace('href="/products/apex-shed" data-discover="true">Shop now<',
                        f'href="{GK}/uslugi-tehnologov/" data-discover="true">Услуги технологов<', 1)
    html = html.replace("/assets/images/3597ffc50a1eb49d7125c4c09e5516d8539e17c2-5000x5000.jpg",
                        "/assets/images/nhl/custom/service-card.png")
    html = html.replace('pointer-events-auto flex flex-wrap gap-primary pt-primary-1/2',
                        'pointer-events-auto flex flex-nowrap gap-primary pt-primary-1/2', 1)

i = html.find(">PENT</span>")
check("pent card", i >= 0)
if i >= 0:
    html = html.replace(">PENT</span>", ">Ингредиенты</span>", 1)
    html = html.replace(
        "Thoughtfully designed to fit anywhere and outlast anything. ",
        "Пищевые ингредиенты безупречного качества.", 1)
    html = html.replace('href="/discover-pent"', f'href="{GK}/ingredients/dlya-khlebnoy-i-konditerskoy-produktsii/"')
    html = html.replace(">Discover Pent<", ">Смотреть каталог<", 1)
    html = html.replace('href="/products/pent-shed" data-discover="true">Shop now<',
                        f'href="{GK}/ingredients/dlya-khlebnoy-i-konditerskoy-produktsii/ingredienty-sobstvennogo-proizvodstva-gk-nkhl/" data-discover="true">Наше производство<', 1)
    html = html.replace("/assets/images/899508847fdb378d64d9eb2cbb662ab05940f2de-5000x5000.jpg",
                        "/assets/images/nhl/custom/ingredients-card.png")

# ============================================================
# 13. Большой блок Log cabins → Собственное производство
# ============================================================
replace_once(">Log Cabins From £3059</span>", ">Собственное производство</span>", "own-prod tagline")
replace_once("Log cabins that stand the test of time ",
             "Оборудование, которое проходит проверку временем", "own-prod h2")
html = html.replace("/assets/images/8b4b987f7153fa84f4c4821a2be1a1b3acd663bc-5000x5000.jpg",
                    "/assets/images/nhl/custom/oborudovanie.png")
# LQIP-плейсхолдер с base64 фото сарая — удалить
lq_i = html.find('src="image/jpeg;base64')
check("own-prod lqip", lq_i >= 0)
if lq_i >= 0:
    img_start = html.rfind("<img", 0, lq_i)
    img_end = html.find("/>", lq_i) + 2
    html = html[:img_start] + html[img_end:]
html = html.replace('href="/discover-cabin"', f'href="{GK}/company/own-production/"')
replace_once(">Discover Log Cabins<", ">О производстве<", "own-prod cta1")
i = html.find(">Shop now from £3059<")
check("own-prod cta2", i >= 0)
if i >= 0:
    a_start = html.rfind("<a ", 0, i)
    a_tag_end = html.find(">", a_start)
    a_tag = re.sub(r'href="[^"]*"', f'href="{GK}/company/own-production/polotna-dlya-lentochnykh-pil/"',
                   html[a_start:a_tag_end])
    html = html[:a_start] + a_tag + html[a_tag_end:]
    html = html.replace(">Shop now from £3059<", ">Запчасти и комплектующие<", 1)

# ============================================================
# 14. УТП-карточки «Easy, from click to shed»
# ============================================================
replace_once(">Easy, from click to shed.</h2>", ">Просто. От заявки до запуска производства.</h2>", "usp heading")

USP = [
    ("10-year guarantee",
     "Every shed is guaranteed for at least 10 years against timber rot, decay or insect infestation. But expect it to last 25.",
     "/assets/images/0d415733d23ac3afc0f62953a00e72a6727d8e4e-334x334.svg",
     "Комплексный подход",
     "Проектирование, поставка, монтаж и обучение персонала — весь цикл из одних рук.",
     "/assets/images/nhl/usp-1.svg"),
    ("Express delivery",
     "FREE fast delivery on a recycled pallet, on your chosen date. No boxes to toss. ",
     "/assets/images/f27a7a75da47468b89d737b7e40f2c1f837d2d26-334x334.svg",
     "Быстрая поставка",
     "Более 3 000 позиций на складе площадью 5 000 м². Отгрузка по России и СНГ.",
     "/assets/images/nhl/usp-2.svg"),
    ("No fuss, free returns",
     "If you’re not happy, we’ll collect your return without charging a collection fee. Simple.  ",
     "/assets/images/dad7983e12f494aa4ceac5da565b6058e4cd5201-334x334.svg",
     "Финансовые решения",
     "Рассрочка за счёт компании, лизинговые программы и банковские гарантии.",
     "/assets/images/nhl/usp-3.svg"),
    ("Rapid customer service",
     "Calls answered quickly by our UK Customer Service team. Rated 4.8* on Trustpilot. ",
     "/assets/images/91c0912d2fdc74f6f8e249200bfd5712708b5eda-334x334.svg",
     "Сервис и запчасти",
     "5 сервисных центров, пусконаладка, ТО и оперативный подбор запчастей.",
     "/assets/images/nhl/usp-4.svg"),
]
for old_h, old_p, old_img, new_h, new_p, new_img in USP:
    replace_once(f">{old_h}</h3>", f">{new_h}</h3>", f"usp h3 {new_h}")
    replace_once(f">{old_p}</p>", f">{new_p}</p>", f"usp p {new_h}")
    html = html.replace(old_img, new_img)

# Левая картинка блока УТП — повар
html = html.replace("/assets/images/901247999f1189d540946dffb9b125670edb09d7-5000x5000.jpg",
                    "/assets/images/nhl/custom/baker.png")

# ============================================================
# 15. Trusted By → Бренды-партнёры
# ============================================================
replace_once(">Trusted By</span>", ">Бренды-партнёры</span>", "trusted-by label")

BRAND_FILES = ["fmak.jpg", "topos.jpg", "chanmag.png", "coral.webp", "hawsheng.png",
               "sottoriva.jpg", "waterjet.jpg", "kgwetter.webp", "finova.webp",
               "foodmate.webp", "webomatic.webp", "espera.webp", "fabbri.webp",
               "ilapak.webp", "dawn.webp", "kandy.webp"]

tb_label = html.find(">Бренды-партнёры</span>")
tb_anchor = html.find('<div class="group flex [gap:var(--gap)] flex-row [--duration:100s] [--gap:4rem]">', tb_label)
check("trusted-by marquee", tb_anchor >= 0)
if tb_anchor >= 0:
    tb_end = find_div_block(tb_anchor)
    row = "".join(
        f'<div class="relative inline"><img loading="lazy" decoding="async" alt="{f.split(".")[0]}" '
        f'src="/assets/images/nhl/brands/{f}" style="height:56px;width:auto;max-width:none" /></div>'
        for f in BRAND_FILES
    )
    copies = "".join(
        f'<div class="flex shrink-0 justify-around [gap:var(--gap)] flex-row motion-safe:animate-marquee items-center">{row}</div>'
        for _ in range(2)
    )
    html = (html[:tb_anchor]
            + '<div class="group flex [gap:var(--gap)] flex-row [--duration:100s] [--gap:4rem]">'
            + copies + "</div>" + html[tb_end:])

# ============================================================
# 16. «Start your shed journey» → заголовок + табы с товарами
# ============================================================
j_i = html.find('<span class="sr-only">Start your shed journey here.</span>')
check("journey heading", j_i >= 0)
if j_i >= 0:
    z_start = html.rfind('<div class="relative z-0">', 0, j_i)
    z_end = find_div_block(z_start)
    html = (html[:z_start]
            + '<div class="relative z-0" data-nhl-fill>Начните модернизацию производства здесь.</div>'
            + html[z_end:])
replace_once(">Popular products</span>", ">Популярное оборудование</span>", "popular label")

PRODUCTS = json.load(open(os.path.join(HERE, "products.json"), encoding="utf-8"))


def pick(src, subs):
    out = []
    for s in subs:
        for it in PRODUCTS[src]:
            if s.lower() in it["name"].lower() and it not in out:
                out.append(it)
                break
    return out


TABS = [
    ("khleb", "Хлебопекарное", f"{GK}/equipment/khlebopekarnoe-i-konditerskoe/", pick("khleb", [
        "Ротационные печи FD-150", "Т-750 TOPOS", "SPM-М FIMAK", "TRIOMAX",
        "DPP - 50", "Hercules MATAS", "тестораскаточные машины INDUSTRIAL", "FD-200",
    ])),
    ("meat", "Мясопереработка", f"{GK}/equipment/dlya-myasopererabotki/",
     PRODUCTS["meat"] + pick("own", ["RYX-1/2-W-Z", "RYX-2/4", "СПУТНИК-WD"])),
    ("upak", "Упаковка", f"{GK}/equipment/upakovochnoe/", pick("upak", [
        "ES 5911", "duoMAT", "ES 7001", "ML-C 2600", "QZ 1000", "ES 7800",
    ])),
    ("ingred", "Ингредиенты", f"{GK}/ingredients/dlya-khlebnoy-i-konditerskoy-produktsii/",
     PRODUCTS["ingredient"]),
    ("own", "Собственное производство", f"{GK}/company/own-production/", pick("own", [
        "Конвейер", "Климат", "расстойные", "Электрический ручной клипсатор Спутник",
        "Полуавтоматический клипсатор Спутник", "RYX-2/6",
    ])),
]

BRANDS_RE = re.compile(
    r"(FIMAK|TOPOS|HASBORG|MATAS|DOVAINA|TEKNO STAMAP|Webomatic|Espera|K\+G Wetter|FINOVA|Opack|Ribon-NHL|ГК НХЛ|ГК «НХЛ»|Спутник|СПУТТИК|СПУТНИК|Aquadoz)", re.I)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def product_card(it, tab_label):
    name = re.sub(r"^ХИТ!\s*", "", it["name"]).strip()
    url = it["url"] if it["url"].startswith("http") else GK + it["url"]
    m = BRANDS_RE.search(name)
    small = it.get("brand") or (m.group(1) if m else tab_label)
    img = it.get("local", "")
    return (
        '<div class="group flex justify-stretch theme-inherit flex-col gap-primary">'
        '<div class="relative overflow-hidden rounded-theme">'
        f'<a href="{url}">'
        '<div class="theme-grey bg-background text-foreground not-prose aspect-h-1 aspect-w-1 relative w-full overflow-hidden rounded-theme">'
        f'<img alt="{esc(name)}" decoding="async" loading="lazy" src="{img}" '
        'class="h-full w-full object-center" style="width:100%;aspect-ratio:1/1;object-fit:cover" />'
        "</div></a></div>"
        '<div class="relative block grow">'
        f'<a class="not-prose absolute inset-0" href="{url}"> </a>'
        '<span class="pointer-events-none relative flex h-full flex-col"><div class="not-prose">'
        '<div class="flex flex-wrap justify-between gap-x-primary-1/4">'
        f'<h3 class="max-w-[80%] shrink-0 grow basis-2/3 font-semibold max-md:text-sm">{esc(name)}</h3></div>'
        f'<div class="pt-1"><small class="block text-[11px]">{esc(small)}</small>'
        '<div class="flex items-center text-xs md:text-xs"><span class="text-nowrap">'
        '<div class="inline-block">Цена по запросу</div></span></div></div>'
        "</div></span></div></div>"
    )


TAB_BTN_CLS = ("relative max-w-[50%] shrink-0 p-primary-1/2 font-headings text-xs font-medium uppercase "
               "tracking-wide text-primary opacity-50 transition-opacity hover:opacity-80 focus:opacity-80 "
               "data-[state=active]:opacity-100 max-md:p-primary-1/4")

ARROW_L = ('<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" '
           'aria-hidden="true" class="h-5 w-5"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 19.5 8.25 12l7.5-7.5"/></svg>')
ARROW_R = ('<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" '
           'aria-hidden="true" class="h-5 w-5"><path stroke-linecap="round" stroke-linejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5"/></svg>')
ARROW_BTN = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" '
             'class="ml-primary-1/4 inline-block size-3 transition-transform group-hover/button:translate-x-1">'
             '<path fill-rule="evenodd" d="M16.72 7.72a.75.75 0 0 1 1.06 0l3.75 3.75a.75.75 0 0 1 0 1.06l-3.75 3.75a.75.75 0 1 1-1.06-1.06l2.47-2.47H3a.75.75 0 0 1 0-1.5h16.19l-2.47-2.47a.75.75 0 0 1 0-1.06Z" clip-rule="evenodd"/></svg>')

CTA_CLS = ("group/button button inline-block text-center py-3 md:py-4 rounded-full no-underline items-center "
           "disabled:cursor-not-allowed disabled:opacity-40 duration-300 transition-all font-medium focus:outline-none "
           "focus:ring-2 focus:ring-offset-2 px-5 md:px-7 border text-primary-foreground bg-primary border-primary "
           "text-xs md:text-sm justify-center disabled:hover:bg-primary disabled:hover:text-primary-foreground "
           "disabled:hover:border-primary hover:bg-accent hover:border-accent hover:text-black shrink-0")

EMBLA_CONTAINER_CLS = ("embla__container grid grid-flow-col items-start auto-cols-[100%] md:auto-cols-[50%] "
                       "lg:auto-cols-[25%] [&>*]:px-primary-1/4 -ml-primary-1/4 md:gap-0 md:[&>*]:px-primary-1/4 "
                       "md:-ml-primary-1/4 lg:gap-0 lg:[&>*]:px-primary-1/4 lg:-ml-primary-1/4")


def tab_panel(key, label, cat_href, items, active):
    cards = "".join(product_card(it, label) for it in items)
    state = "active" if active else "inactive"
    hidden = "" if active else ' hidden=""'
    return (
        f'<div id="tab-nhl-{key}" class="section-anchor absolute top-[-85px]"></div>'
        f'<div data-state="{state}" data-orientation="horizontal" role="tabpanel" data-nhl-panel="{key}"{hidden} tabindex="0">'
        '<div style="opacity: 1;">'
        '<div class="portableText prose max-w-none text-foreground prose-headings:text-foreground '
        "[&>*:not(div,section)]:mx-auto [&>*:not(div,section)]:max-w-[700px] [&>*:not(div,section)]:px-primary "
        '[&>*:not(div,section)]:md:px-0 [&>*:where(div,section)]:max-w-none">'
        '<section class="relative theme-inherit"><div class="space-y-primary2x">'
        '<div class="embla" data-nhl-carousel><div class="">'
        '<div class="embla__viewport overflow-hidden">'
        f'<div class="{EMBLA_CONTAINER_CLS}" style="transform: translate3d(0px, 0px, 0px);">{cards}</div>'
        "</div>"
        '<div class="flex flex-col items-center gap-primary md:flex-row pt-primary">'
        '<div class="flex items-center justify-end gap-primary-1/2 w-full">'
        f'<button type="button" class="embla__prev rounded-full border border-primary/20 p-1 text-primary hover:bg-foreground hover:text-background disabled:text-primary/20 disabled:hover:bg-transparent disabled:hover:text-primary/20" disabled=""><span class="sr-only">Назад</span>{ARROW_L}</button>'
        f'<button type="button" class="embla__next rounded-full border border-primary/20 p-1 text-primary hover:bg-foreground hover:text-background disabled:text-primary/20 disabled:hover:bg-transparent disabled:hover:text-primary/20"><span class="sr-only">Вперёд</span>{ARROW_R}</button>'
        '<div class="embla__dots relative flex mx-auto grow justify-items-stretch"></div>'
        "</div>"
        f'<a class="{CTA_CLS}" href="{cat_href}">Весь каталог{ARROW_BTN}</a>'
        "</div></div></div></div></section></div></div></div>"
    )


tabs_root = html.find('<div dir="ltr" data-orientation="horizontal" class="theme-inherit">')
check("tabs root", tabs_root >= 0)
if tabs_root >= 0:
    tabs_end = find_div_block(tabs_root)
    tab_btns = "".join(
        f'<button type="button" role="tab" aria-selected="{"true" if n == 0 else "false"}" '
        f'data-state="{"active" if n == 0 else "inactive"}" data-nhl-tab="{key}" '
        f'class="{TAB_BTN_CLS}">{label}</button>'
        for n, (key, label, _, _) in enumerate(TABS)
    )
    tablist = (
        '<div role="tablist" aria-orientation="horizontal" tabindex="0" data-orientation="horizontal" style="outline: none;">'
        '<div class="relative mb-primary-1/2"><div class="hidden-scrollbar overflow-x-auto"><div class="relative flex">'
        + tab_btns
        + '<span class="pointer-events-none h-1 w-10 shrink-0"></span>'
        '<span data-nhl-tab-indicator class="absolute bottom-0 h-[1px] bg-accent transition-all duration-300 ease-out" style="left: 0px; width: 0px;"></span>'
        "</div></div>"
        '<span class="absolute bottom-0 block h-[1px] w-full bg-foreground/10"></span>'
        '<span class="pointer-events-none absolute right-0 top-0 h-[calc(100%-0.125rem)] w-10 bg-gradient-to-l from-background to-background/0"></span>'
        "</div></div>"
    )
    panels = "".join(tab_panel(k, lbl, href, items, n == 0) for n, (k, lbl, href, items) in enumerate(TABS))
    html = (html[:tabs_root]
            + '<div dir="ltr" data-orientation="horizontal" class="theme-inherit" data-nhl-tabs>'
            + tablist + panels + "</div>" + html[tabs_end:])

for key, label, _, items in TABS:
    check(f"tab {key}: {len(items)} товаров", len(items) >= 3)

# ============================================================
# 17. Тёмная бегущая строка «Crafting Quality * …»
# ============================================================
mq_i = html.find("Crafting Quality")
check("marquee anchor", mq_i >= 0)
if mq_i >= 0:
    c_start = html.rfind('<div class="embla__container', 0, mq_i)
    c_end = find_div_block(c_start)
    words = ["Проектируем производства", "Поставляем решения", "Гарантируем сервис"]
    slides = ""
    for _ in range(2):
        for w in words:
            slides += f'<div class="embla-slide inline"><p class="whitespace-nowrap">{w}</p></div>'
            slides += '<div class="embla-slide inline"><p class="whitespace-nowrap">*</p></div>'
    html = (html[:c_start]
            + '<div class="embla__container not-prose grid grid-flow-col items-start gap-primary text-5xl '
            'font-medium md:text-9xl" data-nhl-marquee style="transform: translate3d(0px, 0px, 0px);">'
            + slides + "</div>" + html[c_end:])
check("marquee texts", "Crafting Quality" not in html)

# ============================================================
# 18. Видео-блок «A shed-buying experience…»
# ============================================================
replace_once("A shed-buying experience that works for you.\nIt’s simple, really. ",
             "Оснащение производства, которое работает на вас.\nВсё просто.", "video h2")
replace_once(
    "<p>We founded Powersheds in 2019 to fix what traditional shed manufacturers have always missed – like combining long-lasting materials, adaptable features, and quality service.</p>",
    "<p>Компания основана в 1995 году в Нижнем Новгороде как поставщик оборудования для хлебопечения. Сегодня ГК «НХЛ» — это пять департаментов, собственное производство и 250 сотрудников в восьми городах России и СНГ.</p>",
    "video p1")
replace_once(
    "<p>Today, we’re still 100% focused on these things. From picking a Powershed to putting it together, we ensure the whole experience works for you.</p>",
    "<p>Мы отвечаем за результат на каждом шаге: от проекта и поставки до пусконаладки, обучения персонала и снабжения запчастями.</p>",
    "video p2")
html = html.replace("/assets/images/f57f248d2594c40f4686dcc7e64afc1c3f298076-1800x1800.jpg",
                    "/assets/images/nhl/custom/lebedev.png")
i = html.find(">Our story<")
check("our story 2", i >= 0)
if i >= 0:
    a_start = html.rfind("<a ", 0, i)
    a_tag_end = html.find(">", a_start)
    a_tag = re.sub(r'href="[^"]*"', f'href="{GK}/company/history/"', html[a_start:a_tag_end])
    html = html[:a_start] + a_tag + html[a_tag_end:]
    html = html.replace(">Our story<", ">История компании<", 1)
# LQIP рядом с фото видео-блока
lq = html.find('src="image/jpeg;base64', html.find("/assets/images/nhl/proj1.jpg"))
if lq > 0 and lq - html.find("/assets/images/nhl/proj1.jpg") < 3000:
    img_start = html.rfind("<img", 0, lq)
    img_end = html.find("/>", lq) + 2
    html = html[:img_start] + html[img_end:]

# ============================================================
# 19. Extra support → «Больше, чем поставка»
# ============================================================
replace_once(">Discover</span>", ">Поддержка</span>", "support tagline")
replace_once(">Extra support</h2>", ">Больше, чем поставка</h2>", "support h2")

SUPPORT = [
    ("Мастер-классы",
     "Мастер-классы и обучение от технологов НХЛ: рецептуры, новые продукты, работа на оборудовании.",
     f"{GK}/uslugi-tehnologov/master-klassy/", "/assets/images/nhl/custom/masterclass.png"),
    ("Технический сервис",
     "5 сервисных центров, пусконаладка, ТО и оперативная поставка запчастей — производство не останавливается.",
     f"{GK}/service/technical-service/", "/assets/images/nhl/tech-service.jpg"),
    ("Услуги технологов",
     "Вызов технолога, технологический аудит и сопровождение производства на всех этапах.",
     f"{GK}/uslugi-tehnologov/nashi-tekhnologi/", "/assets/images/nhl/custom/technologs.png"),
    ("Собственное производство",
     "Коптильные камеры, расстойные шкафы, конвейеры и клипсаторы производства ГК «НХЛ».",
     f"{GK}/company/own-production/", "/assets/images/nhl/custom/manufacturing.png"),
]

SUP_ARROW = ('<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" '
             'aria-hidden="true" class="inline h-5 w-5 -translate-x-4 transition-transform delay-75 '
             'group-hover/content-carousel-buttons:translate-x-0 group-data-[status=active]/content-carousel-buttons:translate-x-0">'
             '<path stroke-linecap="round" stroke-linejoin="round" d="M13.5 4.5 21 12m0 0-7.5 7.5M21 12H3"/></svg>')
LINK_CLS = ("group/button button inline-block text-center py-3 md:py-4 no-underline items-center "
            "disabled:cursor-not-allowed disabled:opacity-40 duration-300 transition-all focus:outline-none "
            "focus:ring-2 focus:ring-offset-2 rounded-none border-b border-primary text-primary pb-3 px-0 "
            "text-xs md:text-sm justify-center font-bold hover:border-accent disabled:hover:border-primary")


def support_inner():
    btns = "".join(
        f'<button type="button" data-nhl-support-tab="{n}" '
        f'class="{"opacity-100" if n == 0 else "opacity-20"} group/content-carousel-buttons block overflow-hidden '
        f'font-medium tracking-tight transition-opacity text-left" data-status="{"active" if n == 0 else "inactive"}">'
        f'<span class="flex -translate-x-6 items-center gap-1 transition-transform '
        f'group-hover/content-carousel-buttons:translate-x-0 group-data-[status=active]/content-carousel-buttons:translate-x-0">'
        f'{SUP_ARROW}{t[0]}</span>'
        f'<span class="block h-1 w-full bg-primary/20 {"opacity-100" if n == 0 else "opacity-0"}" data-nhl-support-bar>'
        f'<span class="block h-full bg-primary" data-nhl-support-progress style="width: 0%;"></span></span></button>'
        for n, t in enumerate(SUPPORT)
    )
    mobile = "".join(
        f'<div class="prose" data-nhl-support-mob="{n}" style="opacity: {1 if n == 0 else 0.3};">'
        f'<span class="mb-[1.25em] block"><h3 class="my-0 md:hidden">{n + 1}. {t[0]}</h3>'
        f'<span class="block h-0.5 w-full bg-primary/20 opacity-0"></span></span>'
        f'<div class="portableText font-normal [&>:not(div,section)]:opacity-70"><p>{t[1]}</p></div>'
        f'<a class="{LINK_CLS}" href="{t[2]}">{t[0]}{ARROW_BTN}</a></div>'
        for n, t in enumerate(SUPPORT)
    )
    desktop = "".join(
        f'<div class="bottom-10 left-0 w-full md:absolute transition-opacity duration-500" data-nhl-support-text="{n}" '
        f'style="opacity: {1 if n == 0 else 0}; {"" if n == 0 else "visibility:hidden;"}">'
        f'<div class="portableText font-normal [&>:not(div,section)]:opacity-70"><p>{t[1]}</p></div>'
        f'<a class="{LINK_CLS}" href="{t[2]}">{t[0]}{ARROW_BTN}</a></div>'
        for n, t in enumerate(SUPPORT)
    )
    imgs = "".join(
        f'<div class="not-prose absolute right-0 top-0 h-full w-full transition-opacity duration-500" '
        f'data-nhl-support-img="{n}" style="opacity: {1 if n == 0 else 0}; z-index: {1 if n == 0 else 0};">'
        f'<img loading="lazy" decoding="async" class="h-full w-full rounded-theme-small object-cover object-center" '
        f'src="{t[3]}" style="width: 100%; height: 100%;" /></div>'
        for n, t in enumerate(SUPPORT)
    )
    return (
        '<div class="relative" data-nhl-support>'
        '<div class="grid auto-cols-[100%] grid-flow-col items-start gap-primary text-9xl font-medium">'
        '<div class="grid grid-cols-1 md:grid-cols-2 gap-primary3x md:gap-primary3x lg:gap-primary3x items-end md:items-end lg:items-end">'
        '<div class="flex h-full flex-col justify-between max-md:order-1">'
        f'<div class="mb-primary space-y-primary-1/2 text-2xl max-md:hidden md:text-3xl lg:text-5xl">{btns}</div>'
        '<div class="prose relative w-full max-w-96 text-foreground">'
        f'<div class="space-y-primary3x md:hidden">{mobile}</div>'
        f'<div class="max-md:hidden relative">{desktop}</div>'
        "</div></div>"
        '<div class="aspect-h-1 aspect-w-1 relative overflow-hidden rounded-theme-small bg-gray-50 '
        f'md:aspect-h-3 md:aspect-w-2 xl:aspect-h-1 xl:aspect-w-1">{imgs}</div>'
        "</div></div></div>"
    )


sup_anchor = html.find('<div class="theme-grey bg-background text-foreground relative rounded-theme p-10">')
check("support box", sup_anchor >= 0)
if sup_anchor >= 0:
    sup_end = find_div_block(sup_anchor)
    html = (html[:sup_anchor]
            + '<div class="theme-grey bg-background text-foreground relative rounded-theme p-10">'
            + support_inner() + "</div>" + html[sup_end:])

# ============================================================
# 20. «As featured in» — удалить секцию целиком
# ============================================================
f_i = html.find("As featured in")
check("featured anchor", f_i >= 0)
if f_i >= 0:
    s = html.rfind("<section", 0, f_i)
    depth = 0
    for m in re.finditer(r"<section\b|</section>", html[s:]):
        depth += 1 if m.group(0).startswith("<section") else -1
        if depth == 0:
            html = html[:s] + html[s + m.end():]
            break

# ============================================================
# 21. Шоурум + Awards — секция удаляется целиком
# ============================================================
sh_i = html.find("Over 25 stores nationwide")
check("showroom anchor", sh_i >= 0)
if sh_i >= 0:
    # внешняя обёртка: <section class="relative theme-inherit"> с portableText внутри
    s = html.rfind('<section class="relative theme-inherit">', 0, sh_i)
    depth = 0
    for m in re.finditer(r"<section\b|</section>", html[s:]):
        depth += 1 if m.group(0).startswith("<section") else -1
        if depth == 0:
            html = html[:s] + html[s + m.end():]
            break
check("showroom removed", "Over 25 stores nationwide" not in html and "MOST AWARDED" not in html)

# ============================================================
# 22. Отзывы: Trustpilot → Яндекс, русские карточки
# ============================================================
replace_once(">Highly-recommended</span>", ">Отзывы клиентов</span>", "reviews label")
replace_once(">It’s no wonder you love Powersheds.</h3>",
             ">Нам доверяют производители по всей стране.</h3>", "reviews h3")

tp2 = html.find('<div class="trustpilot-widget"')
check("reviews trustpilot", tp2 >= 0)
if tp2 >= 0:
    tp2_end = find_div_block(tp2)
    CLIENT_LOGOS = ["proj1.jpg", "proj2.jpg", "proj3.jpg", "proj3a.jpg", "proj4.jpg", "proj5.jpg",
                    "proj6.jpg", "proj6a.jpg", "proj7.jpg", "proj8.jpg", "proj9a.jpg", "proj11.jpg"]
    logos_row = "".join(
        f'<img loading="lazy" decoding="async" alt="Логотип клиента" src="/assets/images/nhl/{f}" '
        'style="height:40px;width:auto;filter:grayscale(1);opacity:.7" />'
        for f in CLIENT_LOGOS
    )
    badge2 = ('<div class="flex items-center gap-primary-1/4 text-xs" style="height:24px">'
              '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#f5a623" class="h-4 w-4">'
              '<path d="M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8-6.1-3.4-6.1 3.4 1.4-6.8L2.2 9.1l6.9-.8z"/></svg>'
              '<span class="font-medium">4,5 — оценка в Яндексе</span>'
              '<span class="opacity-80">— более 200 оценок</span></div>'
              '<div class="flex flex-wrap items-center justify-center gap-primary pt-primary-1/2">'
              + logos_row + "</div>")
    html = html[:tp2] + badge2 + html[tp2_end:]

REVIEWS = [
    ("Оперативно подобрали и запустили печь",
     "Меняли ротационную печь на производстве. Подобрали конфигурацию под наш цех, привезли со склада и запустили за неделю. Пекари довольны.",
     "Марина, главный технолог пекарни · Казань (март 2026)"),
    ("Сервис, который реально приезжает",
     "Обслуживаемся у НХЛ несколько лет: ТО по графику, запчасти в наличии, инженер на связи. Простоев практически нет.",
     "Сергей, главный механик хлебозавода · Нижний Новгород (февраль 2026)"),
    ("Помогли с рецептурой и обучили смену",
     "Брали ингредиенты и мастер-класс технолога. Новая линейка сдобы вышла в производство за месяц.",
     "Ольга, заведующая производством · Москва (декабрь 2025)"),
    ("Комплексно оснастили мясной цех",
     "От проекта до пусконаладки — одна команда. Термокамеры и куттер работают без нареканий, запчасти со склада.",
     "Дмитрий, директор мясокомбината · Новосибирск (ноябрь 2025)"),
    ("Выручили быстрой поставкой",
     "Срочно нужен был клипсатор — отгрузили со склада в день оплаты, на следующий день уже работал на линии.",
     "Алексей, производство полуфабрикатов · Белгород (январь 2026)"),
]

STAR = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class="inline h-4 w-4">'
        '<path d="M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8-6.1-3.4-6.1 3.4 1.4-6.8L2.2 9.1l6.9-.8z"/></svg>')


def review_card(title, text, author):
    return ('<div class="embla-slide h-full">'
            '<div class="flex h-full min-h-64 flex-col justify-between space-y-primary2x overflow-y-auto '
            'rounded-theme-small p-primary theme-grey bg-background text-foreground">'
            '<div class="color-black">'
            f'<div class="mb-primary-1/2" style="color:#f5a623">{STAR * 5}</div>'
            f'<h4 class="mb-primary-1/4 text-xl font-medium">{title}</h4>'
            '<div class="portableText prose text-xs text-foreground opacity-80">'
            f'<p>{text}</p></div></div>'
            f'<span class="mt-auto font-headings text-2xs uppercase">{author}</span>'
            "</div></div>")


rv_anchor = html.find("Great service from start to finish")
check("reviews cards", rv_anchor >= 0)
if rv_anchor >= 0:
    c_start = html.rfind('<div class="embla__container', 0, rv_anchor)
    # конец тега ищем по inline-стилю: в классах есть символ ">"
    c_tag_end = html.find(');">', c_start) + len(');">')
    check("reviews container tag end", c_tag_end > c_start)
    c_end = find_div_block(c_start)
    cards = "".join(review_card(*r) for r in REVIEWS)
    html = html[:c_tag_end] + cards + html[c_end - len("</div>"):]

# ============================================================
# 23. Callout: оплата / доставка / поддержка — секция удаляется целиком
# ============================================================
co_i = html.find("Secure & Flexible Payment options")
check("callout anchor", co_i >= 0)
if co_i >= 0:
    s = html.rfind("<section", 0, co_i)
    depth = 0
    for m in re.finditer(r"<section\b|</section>", html[s:]):
        depth += 1 if m.group(0).startswith("<section") else -1
        if depth == 0:
            html = html[:s] + html[s + m.end():]
            break
check("callout removed", "Secure & Flexible Payment" not in html)

# ============================================================
# 24. Newsletter
# ============================================================
replace_once("<h3>Sign up to our newsletter for 5% off all products*</h3>",
             "<h3>Подпишитесь на новости и акции ГК «НХЛ»</h3>", "newsletter h3")
replace_once('placeholder="Email"', 'placeholder="Ваш e-mail"', "newsletter placeholder")
replace_once('method="post" action="/api/newsletter"', 'method="post" action="#" data-nhl-form', "newsletter form")
i = html.find(">Subscribe<")
check("newsletter submit", i >= 0)
html = html.replace(">Subscribe<", ">Подписаться<", 1)
replace_span(
    "<p>Registration for the newsletter", "</p>",
    f'<p>Подписываясь на рассылку, вы соглашаетесь с <a class="font-bold text-current underline transition-opacity duration-200 hover:opacity-60" href="{GK}/policy/">политикой конфиденциальности</a>. Отписаться можно в любой момент.</p>',
    "newsletter policy")

# ============================================================
# 25. Футер — редизайн: карточка с вырезанными уголками + силуэт
# ============================================================
F_ARROW = ('<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" '
           'stroke="currentColor" aria-hidden="true" class="inline h-3 w-3 shrink-0">'
           '<path stroke-linecap="round" stroke-linejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5"/></svg>')

FOOTER_COL1 = [
    ("Хлебопекарное оборудование", f"{GK}/equipment/khlebopekarnoe-i-konditerskoe/"),
    ("Мясопереработка", f"{GK}/equipment/dlya-myasopererabotki/"),
    ("Упаковочное оборудование", f"{GK}/equipment/upakovochnoe/"),
    ("Ритейл и HoReCa", f"{GK}/departament-riteyla-i-horeca/"),
    ("Ингредиенты", f"{GK}/ingredients/"),
    ("Запчасти", f"{GK}/spare-parts/"),
    ("Готовые решения", f"{GK}/gotovye-resheniya/dlya-khlebopekarnoy-otrasli/"),
]
FOOTER_COL2 = [
    ("Проектирование", f"{GK}/service/design/"),
    ("Технический сервис", f"{GK}/service/technical-service/"),
    ("Услуги технологов", f"{GK}/uslugi-tehnologov/"),
    ("Мастер-классы", f"{GK}/uslugi-tehnologov/master-klassy/"),
    ("Финансовые решения", f"{GK}/service/finance/"),
]
FOOTER_COL3 = [
    ("Новости компании", f"{GK}/events/news/"),
    ("О компании", f"{GK}/company/nhl/"),
    ("Работа в НХЛ", f"{GK}/company/job/"),
    ("Контакты", f"{GK}/contacts/maps/"),
]

SOCIAL_ICON_VK = ('<path d="M27.87 10.72c.19-.63 0-1.1-.9-1.1h-2.98c-.75 0-1.1.4-1.29.83 0 0-1.51 3.69-3.65 6.08-.69.7-1 .92-1.37.92-.19 0-.46-.22-.46-.85v-6.08c0-.76-.22-1.1-.85-1.1h-4.7c-.48 0-.76.35-.76.68 0 .72 1.07.88 1.18 2.9v4.39c0 .96-.17 1.14-.55 1.14-1 0-3.44-3.71-4.89-7.95-.29-.82-.57-1.15-1.32-1.15H2.36c-.85 0-1.02.4-1.02.83 0 .78.99 4.7 4.63 9.88 2.43 3.55 5.85 5.47 8.97 5.47 1.88 0 2.11-.42 2.11-1.14v-2.63c0-.85.18-1.01.78-1.01.44 0 1.2.22 2.97 1.94 2.02 2.04 2.36 2.96 3.49 2.96h2.98c.85 0 1.27-.42.02-1.7-1.9-2.37-1.96-2.44-.35-4.65 1.97-2.42 4.5-6.53 4.7-7.63" fill="currentColor"/>'
                    )
SOCIAL_ICON_RUTUBE = ('<path d="M16 4.5C9.65 4.5 4.5 9.65 4.5 16S9.65 27.5 16 27.5 27.5 22.35 27.5 16 22.35 4.5 16 4.5Zm0 2c5.25 0 9.5 4.25 9.5 9.5s-4.25 9.5-9.5 9.5S6.5 21.25 6.5 16 10.75 6.5 16 6.5Z" fill="currentColor"/>'
                       '<path d="M13 11.2v9.6c0 .5.55.82 1 .58l8.7-4.8c.46-.26.46-.9 0-1.16l-8.7-4.8c-.45-.24-1 .08-1 .58Z" fill="currentColor"/>'
                       )
SOCIAL_ICON_MAX = ('<path d="M9 21.5V10.5C9 9.67 9.67 9 10.5 9h11c.83 0 1.5.67 1.5 1.5v7c0 .83-.67 1.5-1.5 1.5H14l-3.6 3.15c-.5.44-1.4.09-1.4-.65Z" fill="currentColor"/>'
                    )

SOCIALS = [
    ("ВКонтакте — хлебопечение", "https://vk.com/nhl_hleb", SOCIAL_ICON_VK),
    ("ВКонтакте — мясопереработка", "https://vk.com/nhl_meat", SOCIAL_ICON_VK),
    ("RuTube-канал", "https://rutube.ru/channel/25826706/", SOCIAL_ICON_RUTUBE),
    ("Мессенджер Max", "https://max.ru/join/g-rtERfQhoHcmQ-2YoOABL1bjXZvpYLBzDs3Wqu-kkc", SOCIAL_ICON_MAX),
]


def footer_col(title, items):
    lis = "".join(
        f'<a href="{href}">{label}{F_ARROW}</a>' for label, href in items
    )
    return f'<div data-nhl-footer-col><div data-nhl-footer-col-title>{title}</div>{lis}</div>'


def social_icon(label, href, glyph):
    return (f'<a href="{href}" title="{label}" aria-label="{label}">'
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none">{glyph}</svg></a>')


footer_start = html.find('<footer')
check("footer tag", footer_start >= 0)
footer_end = html.find('</footer>') + len('</footer>')
check("footer end", footer_end > footer_start)

new_footer = (
    '<footer aria-labelledby="footer-heading" data-nhl-footer class="theme-dark bg-background text-foreground relative">'
    '<h2 id="footer-heading" class="sr-only">Футер</h2>'
    '<div data-nhl-footer-inner class="pt-primary2x md:pt-primary3x pb-primary md:pb-primary2x pl-primary-1/2 md:pl-primary lg:pl-primary2x pr-primary-1/2 md:pr-primary lg:pr-primary2x">'

    # верх: логотип + CTA слева, соцсети справа
    '<div class="flex flex-wrap items-start justify-between gap-primary2x pb-primary2x">'
    '<div class="space-y-primary max-w-md">'
    '<img loading="lazy" decoding="async" class="h-9 w-auto" src="/assets/images/nhl/mini.svg" alt="ГК «НХЛ»" />'
    '<div class="portableText prose"><h3 class="text-2xl md:text-3xl font-medium tracking-tight">'
    'Подпишитесь на новости и акции ГК «НХЛ»</h3></div>'
    '<form method="post" action="#" data-nhl-form>'
    '<div class="w-full max-w-sm space-y-primary theme-grey inline-block">'
    '<fieldset class="space-y-primary disabled:cursor-not-allowed disabled:opacity-50">'
    '<div class="relative flex items-stretch justify-stretch rounded-full p-1 theme-grey bg-background text-foreground">'
    '<div class="relative inline-flex grow">'
    '<input type="email" class="rounded-full bg-background text-foreground border-background border w-full '
    'placeholder:text-foreground/50 transparent focus:text-foreground disabled:bg-background '
    'disabled:cursor-not-allowed text-sm px-3.5 py-3" name="email" placeholder="Ваш e-mail" autocomplete="email" id="email" />'
    '<label class="sr-only" for="email">Email</label></div>'
    '<button class="group/button button inline-block text-center py-3 md:py-4 rounded-full no-underline items-center '
    'disabled:cursor-not-allowed disabled:opacity-40 duration-300 transition-all font-medium focus:outline-none '
    'focus:ring-2 focus:ring-offset-2 px-5 md:px-7 border border-primary text-xs md:text-sm justify-center '
    'disabled:hover:bg-primary disabled:hover:text-primary-foreground disabled:hover:border-primary hover:bg-accent '
    'hover:border-accent hover:text-black theme-dark bg-background text-foreground w-1/3 md:w-auto" type="submit">'
    f'Подписаться{F_ARROW}</button></div></fieldset></div></form>'
    '<div class="portableText prose text-xs opacity-70"><p>Подписываясь на рассылку, вы соглашаетесь с '
    f'<a class="font-bold text-current underline transition-opacity duration-200 hover:opacity-60" href="{GK}/policy/">'
    'политикой конфиденциальности</a>. Отписаться можно в любой момент.</p></div>'
    '</div>'
    '<div class="flex flex-col items-end gap-primary">'
    '<div data-nhl-footer-badge>'
    '<img src="/assets/images/nhl/cup.svg" alt="" style="filter: brightness(0) invert(1);" />'
    '<span>ТОП-3 поставщик хлебопекарного оборудования России</span></div>'
    '<div data-nhl-footer-social class="flex items-center gap-2">'
    + "".join(social_icon(*s) for s in SOCIALS) +
    '</div></div>'
    '</div>'

    # средняя часть: контакты + 3 колонки ссылок
    '<div class="grid grid-cols-2 gap-primary2x border-t border-white/10 pt-primary2x md:grid-cols-5">'
    '<div class="col-span-2 space-y-primary md:col-span-2">'
    '<div data-nhl-footer-col-title>Контакты</div>'
    '<div class="space-y-1 text-sm">'
    '<a href="tel:+78312883884" class="block font-medium text-foreground no-underline">+7 831 2-883-884</a>'
    '<div class="opacity-60">Пн–Пт, 9:00 – 17:30</div></div>'
    '<a href="mailto:nhl@gk-nhl.ru" class="block text-sm font-medium text-foreground no-underline">nhl@gk-nhl.ru</a>'
    f'<a href="{GK}/contacts/maps/" class="inline-flex items-center gap-1 text-sm font-medium text-foreground no-underline">'
    f'603003, г. Нижний Новгород, ул. Свободы, д. 63{F_ARROW}</a>'
    '</div>'
    + footer_col("Оборудование", FOOTER_COL1)
    + footer_col("Услуги", FOOTER_COL2)
    + footer_col("Компания", FOOTER_COL3) +
    '</div>'

    # низ: юр. блок
    '<div class="mt-primary2x flex flex-col gap-primary border-t border-white/10 pt-primary md:flex-row md:items-center md:justify-between">'
    '<ul class="flex flex-wrap gap-primary text-xs opacity-70">'
    f'<li><a href="{GK}/policy/" class="no-underline hover:opacity-100">Политика конфиденциальности</a></li>'
    f'<li><a href="{GK}/company/rekvizity/" class="no-underline hover:opacity-100">Реквизиты компании</a></li>'
    '</ul>'
    '<div class="text-xs opacity-70 md:text-right">'
    '<p>© 2026 · ООО «НХ-Логистик» (ГК «НХЛ»). Все права защищены</p>'
    '<p>ИНН 5257154509</p></div></div>'
    '<p class="pt-primary text-xs opacity-40">Рассрочка и лизинг предоставляются банками-партнёрами и '
    'лизинговыми компаниями. Подробности уточняйте у менеджеров ГК «НХЛ».</p>'

    '</div>'  # data-nhl-footer-inner
    '</footer>'
)

html = html[:footer_start] + new_footer + html[footer_end:]

# ============================================================
# 26. Чистка: Bazaarvoice-CSS, скрипт анимаций
# ============================================================
bv_css = html.find("CleanSlate")
check("bv css", bv_css >= 0)
if bv_css >= 0:
    s_start = html.rfind("<style", 0, bv_css)
    s_end = html.find("</style>", bv_css) + len("</style>")
    html = html[:s_start] + html[s_end:]

# Артефакты браузерного расширения asbplayer из слепка
asb = html.find('asbplayer-drag-zone-initial')
if asb >= 0:
    cut_div_block('asbplayer-drag-zone-initial', "asbplayer div")
html = html.replace(" asbplayer-token-container", "")

# CSS баннера CookieYes
cky_css = html.find('<style id="cky-style">')
check("cky css", cky_css >= 0)
if cky_css >= 0:
    s_end = html.find("</style>", cky_css) + len("</style>")
    html = html[:cky_css] + html[s_end:]
html = html.replace('<link rel="modulepreload" as="script" crossorigin="" />', "")

# Инлайновые SVG-иконки, потерявшие data:-префикс при снятии слепка
html = html.replace('src="image/svg+xml,', 'src="data:image/svg+xml,')

# Оставшиеся LQIP-плейсхолдеры (битые base64 без data:) — удалить
while True:
    lq = html.find('src="image/jpeg;base64')
    if lq < 0:
        lq = html.find('src="image/png;base64')
    if lq < 0:
        break
    img_start = html.rfind("<img", 0, lq)
    img_end = html.find("/>", lq) + 2
    html = html[:img_start] + html[img_end:]

replace_once('<script src="/assets/js/animations.js" defer></script>',
             '<script src="/assets/js/nhl.js" defer></script>', "js swap")

# ============================================================
# 27. Зачистка srcset у заменённых картинок и трекинг-пикселей
# ============================================================
def strip_srcset_for_nhl(m):
    tag = m.group(0)
    if 'src="/assets/images/nhl/' in tag:
        tag = re.sub(r'\s?srcset="[^"]*"', "", tag)
        tag = re.sub(r'\s?sizes="[^"]*"', "", tag)
    return tag

html = re.sub(r"<img [^>]*/>", strip_srcset_for_nhl, html)

# Bing UET beacon (скрытый пиксель из слепка)
html = re.sub(r'<img id="batBeacon[^>]*/?>', "", html)
check("no bat.bing", "bat.bing" not in html)

# ============================================================
# Финал
# ============================================================
open(DST, "w", encoding="utf-8").write(html)
fails = [n for n, ok in _checks if not ok]
print(f"checks: {len(_checks) - len(fails)}/{len(_checks)} ok; size: {len(html)}")
if fails:
    print("FAILED:", fails)
    sys.exit(1)

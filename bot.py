import json
import os
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional

DATA_FILE = "events.json"
DATE_FMT = "%Y-%m-%d"
TIME_FMT = "%H:%M"


# -----------------------------
# Helpers: loading/saving
# -----------------------------
def load_events() -> List[Dict]:
    """Load events list from JSON file."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
    except json.JSONDecodeError:
        pass
    return []


def save_events(events: List[Dict]) -> None:
    """Save events list to JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False, indent=2)


# -----------------------------
# Helpers: parsing/formatting
# -----------------------------
def parse_date(date_str: str) -> Optional[date]:
    """Parse date in YYYY-MM-DD format."""
    try:
        return datetime.strptime(date_str.strip(), DATE_FMT).date()
    except ValueError:
        return None


def parse_time(time_str: str) -> Optional[datetime.time]:
    """Parse time in HH:MM format."""
    try:
        return datetime.strptime(time_str.strip(), TIME_FMT).time()
    except ValueError:
        return None


def combine_dt(d: date, t) -> datetime:
    return datetime(d.year, d.month, d.day, t.hour, t.minute)


def event_start_dt(ev: Dict) -> datetime:
    d = parse_date(ev["date"])
    t = datetime.strptime(ev["start"], TIME_FMT).time()
    return combine_dt(d, t)


def event_end_dt(ev: Dict) -> datetime:
    d = parse_date(ev["date"])
    end_str = ev.get("end")
    if end_str:
        t = datetime.strptime(end_str, TIME_FMT).time()
        return combine_dt(d, t)
    # якщо end немає — використовуємо duration_min (або 60 хв за замовчуванням)
    start = event_start_dt(ev)
    duration = int(ev.get("duration_min", 60))
    return start + timedelta(minutes=duration)


def format_event(ev: Dict, idx: int) -> str:
    end = ev.get("end")
    duration = ev.get("duration_min")
    end_part = f" - {end}" if end else (f" (+{duration} хв)" if duration else "")
    return (f"[{idx}] {ev['title']} | {ev['date']} {ev['start']}{end_part} | "
            f"Категорія: {ev.get('category', '-')}")


# -----------------------------
# Business logic
# -----------------------------
def sort_events(events: List[Dict]) -> List[Dict]:
    return sorted(events, key=lambda e: event_start_dt(e))


def has_conflict(new_ev: Dict, events: List[Dict], ignore_index: Optional[int] = None) -> bool:
    """Check time overlap on same date."""
    new_start = event_start_dt(new_ev)
    new_end = event_end_dt(new_ev)

    for i, ev in enumerate(events):
        if ignore_index is not None and i == ignore_index:
            continue
        if ev["date"] != new_ev["date"]:
            continue

        s = event_start_dt(ev)
        e = event_end_dt(ev)

        # overlap condition: start < other_end AND end > other_start
        if new_start < e and new_end > s:
            return True
    return False


def show_all(events: List[Dict]) -> None:
    if not events:
        print("📭 Подій поки немає.")
        return
    events = sort_events(events)
    print("📅 Усі події:")
    for i, ev in enumerate(events, start=1):
        print("  " + format_event(ev, i))


def filter_by_date(events: List[Dict], d: date) -> List[Dict]:
    ds = d.strftime(DATE_FMT)
    return [ev for ev in events if ev["date"] == ds]


def filter_by_period(events: List[Dict], d1: date, d2: date) -> List[Dict]:
    if d2 < d1:
        d1, d2 = d2, d1
    res = []
    for ev in events:
        ev_d = parse_date(ev["date"])
        if ev_d and d1 <= ev_d <= d2:
            res.append(ev)
    return res


def filter_by_category(events: List[Dict], cat: str) -> List[Dict]:
    cat = cat.strip().lower()
    return [ev for ev in events if ev.get("category", "").strip().lower() == cat]


def search_by_word(events: List[Dict], word: str) -> List[Dict]:
    word = word.strip().lower()
    res = []
    for ev in events:
        title = ev.get("title", "").lower()
        cat = ev.get("category", "").lower()
        if word in title or word in cat:
            res.append(ev)
    return res


def current_week_range(today: date) -> (date, date):
    # week: Monday..Sunday
    start = today - timedelta(days=today.weekday())
    end = start + timedelta(days=6)
    return start, end


def events_today(events: List[Dict]) -> List[Dict]:
    return filter_by_date(events, date.today())


def events_tomorrow(events: List[Dict]) -> List[Dict]:
    return filter_by_date(events, date.today() + timedelta(days=1))


def nearest_event(events: List[Dict]) -> Optional[Dict]:
    now = datetime.now()
    future = [ev for ev in events if event_start_dt(ev) >= now]
    if not future:
        return None
    return sort_events(future)[0]


# -----------------------------
# UI / Commands
# -----------------------------
def greeting() -> None:
    print("👋 Привіт! Я бот-організатор подій.")
    print("Введи команду 'допомога', щоб побачити список можливостей.")


def help_menu() -> None:
    print("""
📌 Доступні команди:
- допомога               : показати список команд
- додати подію           : додати нову подію
- показати події         : показати всі події
- події на тиждень       : події поточного тижня
- фільтр дата            : події на конкретну дату
- фільтр період          : події між двома датами
- фільтр категорія       : події за категорією
- пошук                  : пошук за словом у назві/описі(категорії)
- редагувати подію       : змінити подію за номером
- видалити подію         : видалити подію за номером
- події на сьогодні      : нагадування на сьогодні
- події на завтра        : нагадування на завтра
- найближча подія        : показати найближчу майбутню подію
- вийти                  : завершити роботу
""")


def input_nonempty(prompt: str) -> str:
    while True:
        s = input(prompt).strip()
        if s:
            return s
        print("⚠️ Поле не може бути порожнім.")


def input_date(prompt: str) -> date:
    while True:
        s = input(prompt).strip()
        d = parse_date(s)
        if d:
            return d
        print("⚠️ Невірний формат дати. Треба YYYY-MM-DD.")


def input_time(prompt: str) -> str:
    while True:
        s = input(prompt).strip()
        t = parse_time(s)
        if t:
            return s
        print("⚠️ Невірний формат часу. Треба HH:MM (наприклад 09:30).")


def input_end_or_duration() -> Dict:
    """
    User can provide end time (HH:MM) or duration in minutes.
    """
    while True:
        choice = input("Час завершення (HH:MM) або тривалість у хвилинах (наприклад 90). Enter щоб пропустити: ").strip()
        if choice == "":
            return {}  # nothing provided
        # try end time
        if parse_time(choice):
            return {"end": choice}
        # try duration
        if choice.isdigit() and int(choice) > 0:
            return {"duration_min": int(choice)}
        print("⚠️ Введи HH:MM або число хвилин, або Enter щоб пропустити.")


def cmd_add(events: List[Dict]) -> None:
    print("➕ Додавання події")
    title = input_nonempty("Назва події: ")
    d = input_date("Дата (YYYY-MM-DD): ")
    start = input_time("Час початку (HH:MM): ")
    category = input_nonempty("Категорія/опис: ")

    extra = input_end_or_duration()

    new_ev = {
        "title": title,
        "date": d.strftime(DATE_FMT),
        "start": start,
        "category": category
    }
    new_ev.update(extra)

    # conflict check
    if has_conflict(new_ev, events):
        print("⚠️ УВАГА: є конфлікт часу з іншою подією цього дня!")
        ans = input("Додати все одно? (так/ні): ").strip().lower()
        if ans not in ("так", "т", "y", "yes"):
            print("❌ Скасовано.")
            return

    events.append(new_ev)
    save_events(events)
    print("✅ Подію додано та збережено.")


def pick_event_index(events: List[Dict]) -> Optional[int]:
    if not events:
        print("📭 Подій немає.")
        return None
    show_all(events)
    while True:
        s = input("Введи номер події: ").strip()
        if not s.isdigit():
            print("⚠️ Введи число.")
            continue
        idx = int(s) - 1
        if 0 <= idx < len(sort_events(events)):
            # важливо: працюємо із відсортованим списком -> треба знайти відповідну подію в оригінальному
            sorted_list = sort_events(events)
            chosen = sorted_list[idx]
            # повертаємо індекс у оригінальному списку
            for i, ev in enumerate(events):
                if ev is chosen:
                    return i
            # fallback: по значеннях (якщо копії)
            for i, ev in enumerate(events):
                if ev == chosen:
                    return i
        print("⚠️ Немає події з таким номером.")


def cmd_delete(events: List[Dict]) -> None:
    print("🗑️ Видалення події")
    idx = pick_event_index(events)
    if idx is None:
        return
    ev = events[idx]
    ans = input(f"Точно видалити '{ev['title']}'? (так/ні): ").strip().lower()
    if ans in ("так", "т", "y", "yes"):
        events.pop(idx)
        save_events(events)
        print("✅ Видалено.")
    else:
        print("❌ Скасовано.")


def cmd_edit(events: List[Dict]) -> None:
    print("✏️ Редагування події")
    idx = pick_event_index(events)
    if idx is None:
        return

    ev = events[idx]
    print("Поточні дані:", format_event(ev, 1))

    print("""
Що змінити?
1 - назву
2 - дату
3 - час початку
4 - категорію/опис
5 - час завершення / тривалість
0 - скасувати
""")
    choice = input("Твій вибір: ").strip()

    edited = dict(ev)

    if choice == "1":
        edited["title"] = input_nonempty("Нова назва: ")
    elif choice == "2":
        edited["date"] = input_date("Нова дата (YYYY-MM-DD): ").strftime(DATE_FMT)
    elif choice == "3":
        edited["start"] = input_time("Новий час початку (HH:MM): ")
    elif choice == "4":
        edited["category"] = input_nonempty("Нова категорія/опис: ")
    elif choice == "5":
        # remove old end/duration and set new
        edited.pop("end", None)
        edited.pop("duration_min", None)
        extra = input_end_or_duration()
        edited.update(extra)
    elif choice == "0":
        print("❌ Скасовано.")
        return
    else:
        print("⚠️ Невірний вибір.")
        return

    # check conflicts
    if has_conflict(edited, events, ignore_index=idx):
        print("⚠️ УВАГА: після змін є конфлікт часу з іншою подією цього дня!")
        ans = input("Зберегти все одно? (так/ні): ").strip().lower()
        if ans not in ("так", "т", "y", "yes"):
            print("❌ Скасовано.")
            return

    events[idx] = edited
    save_events(events)
    print("✅ Зміни збережено.")


def cmd_week(events: List[Dict]) -> None:
    today = date.today()
    start, end = current_week_range(today)
    week_events = filter_by_period(events, start, end)
    week_events = sort_events(week_events)

    print(f"🗓️ Події поточного тижня ({start.strftime(DATE_FMT)} — {end.strftime(DATE_FMT)}):")
    if not week_events:
        print("📭 Нічого не заплановано.")
        return
    for i, ev in enumerate(week_events, start=1):
        print("  " + format_event(ev, i))


def cmd_filter_date(events: List[Dict]) -> None:
    d = input_date("Дата для фільтра (YYYY-MM-DD): ")
    res = sort_events(filter_by_date(events, d))
    print(f"📌 Події на {d.strftime(DATE_FMT)}:")
    if not res:
        print("📭 Немає подій.")
        return
    for i, ev in enumerate(res, start=1):
        print("  " + format_event(ev, i))


def cmd_filter_period(events: List[Dict]) -> None:
    d1 = input_date("Дата початку (YYYY-MM-DD): ")
    d2 = input_date("Дата кінця (YYYY-MM-DD): ")
    res = sort_events(filter_by_period(events, d1, d2))
    print(f"📌 Події за період {min(d1, d2).strftime(DATE_FMT)} — {max(d1, d2).strftime(DATE_FMT)}:")
    if not res:
        print("📭 Немає подій.")
        return
    for i, ev in enumerate(res, start=1):
        print("  " + format_event(ev, i))


def cmd_filter_category(events: List[Dict]) -> None:
    cat = input_nonempty("Категорія: ")
    res = sort_events(filter_by_category(events, cat))
    print(f"📌 Події за категорією '{cat}':")
    if not res:
        print("📭 Немає подій.")
        return
    for i, ev in enumerate(res, start=1):
        print("  " + format_event(ev, i))


def cmd_search(events: List[Dict]) -> None:
    w = input_nonempty("Слово для пошуку: ")
    res = sort_events(search_by_word(events, w))
    print(f"🔎 Результати пошуку за '{w}':")
    if not res:
        print("📭 Нічого не знайдено.")
        return
    for i, ev in enumerate(res, start=1):
        print("  " + format_event(ev, i))


def cmd_today(events: List[Dict]) -> None:
    res = sort_events(events_today(events))
    print("📌 Події на сьогодні:")
    if not res:
        print("📭 Немає подій.")
        return
    for i, ev in enumerate(res, start=1):
        print("  " + format_event(ev, i))


def cmd_tomorrow(events: List[Dict]) -> None:
    res = sort_events(events_tomorrow(events))
    print("📌 Події на завтра:")
    if not res:
        print("📭 Немає подій.")
        return
    for i, ev in enumerate(res, start=1):
        print("  " + format_event(ev, i))


def cmd_nearest(events: List[Dict]) -> None:
    ev = nearest_event(events)
    print("⏭️ Найближча подія:")
    if not ev:
        print("📭 Немає майбутніх подій.")
        return
    print("  " + format_event(ev, 1))


def main() -> None:
    events = load_events()
    greeting()

    while True:
        cmd = input("\n> ").strip().lower()

        if cmd in ("вийти", "exit", "quit", "q"):
            print("👋 Бувай! Гарного дня.")
            break
        elif cmd in ("допомога", "help", "h"):
            help_menu()
        elif cmd == "додати подію":
            cmd_add(events)
        elif cmd == "показати події":
            show_all(events)
        elif cmd == "події на тиждень":
            cmd_week(events)
        elif cmd == "фільтр дата":
            cmd_filter_date(events)
        elif cmd == "фільтр період":
            cmd_filter_period(events)
        elif cmd == "фільтр категорія":
            cmd_filter_category(events)
        elif cmd == "пошук":
            cmd_search(events)
        elif cmd == "редагувати подію":
            cmd_edit(events)
        elif cmd == "видалити подію":
            cmd_delete(events)
        elif cmd == "події на сьогодні":
            cmd_today(events)
        elif cmd == "події на завтра":
            cmd_tomorrow(events)
        elif cmd == "найближча подія":
            cmd_nearest(events)
        elif cmd == "":
            continue
        else:
            print("🤔 Не розумію команду. Введи 'допомога'.")


if __name__ == "__main__":
    main()
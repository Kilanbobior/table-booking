"""Тексты уведомлений по типам событий. Вернуть None — уведомление не нужно."""
from datetime import datetime


def _when(d: dict) -> str:
    try:
        return datetime.fromisoformat(d["starts_at"]).strftime("%d.%m.%Y в %H:%M")
    except (KeyError, ValueError):
        return d.get("starts_at", "")


def _details(d: dict) -> str:
    return (f"  Ресторан: {d.get('restaurant_name')}\n  Когда: {_when(d)}\n  Гостей: {d.get('guests')}\n"
            f"  Столик: {d.get('table_code')}\n  Депозит: {d.get('deposit')} {d.get('currency')}")


def render(event_type: str, d: dict, name: str) -> tuple[str, str] | None:
    place = d.get("restaurant_name", "")
    if event_type == "user.registered":
        return ("Добро пожаловать в TableBook!",
                f"Здравствуйте, {name}!\n\nВаш аккаунт создан. Укажите телефон в профиле — и можно бронировать столики.")
    if event_type == "booking.created":
        return (f"Бронь в {place} ожидает депозит",
                f"Здравствуйте, {name}!\n\nМы удерживаем для вас столик:\n\n{_details(d)}\n\n"
                "Оплатите депозит, чтобы подтвердить бронь. Депозит засчитывается в счёт.")
    if event_type == "booking.confirmed":
        return (f"Бронь в {place} подтверждена",
                f"Здравствуйте, {name}!\n\nДепозит {d['deposit']} {d['currency']} получен, бронь подтверждена.\n\n"
                f"{_details(d)}\n\nЖдём вас!")
    if event_type == "payment.failed":
        return ("Депозит не прошёл",
                f"Здравствуйте, {name}!\n\nОплата депозита не прошла (причина: {d.get('reason')}). Бронь отменена, "
                "столик освобождён — можно забронировать заново.")
    if event_type == "booking.cancelled" and d.get("reason") == "customer":   # при неуспешной оплате уже есть письмо
        return (f"Бронь в {place} отменена",
                f"Здравствуйте, {name}!\n\nБронь на {_when(d)} отменена по вашему запросу.")
    if event_type == "booking.seated":
        return (f"Добро пожаловать в {place}", f"Здравствуйте, {name}!\n\nПриятного аппетита!")
    if event_type == "booking.completed":
        return (f"Спасибо, что были в {place}", f"Здравствуйте, {name}!\n\nСпасибо за визит! Будем рады видеть вас снова.")
    return None

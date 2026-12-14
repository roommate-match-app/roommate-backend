"""Локализация стандартных ошибок FastAPI/Pydantic на русский язык."""

from typing import Any

FIELD_LABELS: dict[str, str] = {
    "email": "электронная почта",
    "password": "пароль",
    "refresh_token": "токен обновления",
    "first_name": "имя",
    "age": "возраст",
    "gender": "пол",
    "city": "город",
    "district": "район",
    "metro_station": "метро",
    "minutes_to_metro": "минуты до метро",
    "bio": "описание о себе",
    "photo_url": "фото",
    "hobbies": "интересы",
    "bad_habits": "привычки",
    "preferences": "предпочтения",
    "age_min": "минимальный возраст",
    "age_max": "максимальный возраст",
    "gender_preference": "предпочтение по полу",
    "budget_max": "бюджет",
    "city_preference": "город",
    "district_preference": "район",
    "metro_preference": "метро",
    "smoking_preference": "отношение к курению",
    "pets_preference": "отношение к животным",
    "guests_preference": "отношение к гостям",
    "sleep_mode_preference": "режим дня",
    "noise_preference": "отношение к шуму",
    "smoking": "курение",
    "pets": "животные",
    "sleep_mode": "режим дня",
    "guests": "гости",
    "room_price": "стоимость комнаты",
    "total_rooms": "количество комнат",
    "area": "площадь",
    "move_in_date": "дата заселения",
    "description": "описание",
    "free": "статус объявления",
    "address": "адрес",
    "street": "улица",
    "house_number": "номер дома",
    "rules": "правила проживания",
    "amenities": "удобства",
    "photos": "фотографии",
    "url": "ссылка на фото",
    "is_main": "главное фото",
    "position": "порядок фото",
    "target_type": "тип записи",
    "target_id": "идентификатор записи",
    "reason": "причина жалобы",
    "status": "статус",
    "content": "текст сообщения",
    "comment": "комментарий",
    "reviewed_user_id": "пользователь",
    "rating": "оценка",
    "message": "сообщение",
    "file": "файл",
}

HTTP_DETAILS_RU: dict[str, str] = {
    "Not Found": "Запись не найдена",
    "Method Not Allowed": "Метод запроса не поддерживается",
    "Not authenticated": "Требуется авторизация",
    "Forbidden": "Доступ запрещён",
    "Internal Server Error": "Внутренняя ошибка сервера",
    "Unprocessable Entity": "Проверьте правильность заполнения полей",
    "Bad Request": "Некорректный запрос",
}


def _field_label(location: tuple[Any, ...]) -> str:
    parts = [str(part) for part in location if part not in ("body", "query", "path", "header")]
    if not parts:
        return "данные"
    return FIELD_LABELS.get(parts[-1], parts[-1].replace("_", " "))


def translate_validation_error(error: dict[str, Any]) -> str:
    """Преобразовать одну ошибку Pydantic в понятное русское сообщение."""
    error_type = str(error.get("type", ""))
    context = error.get("ctx") or {}
    label = _field_label(tuple(error.get("loc", ())))
    message = str(error.get("msg", ""))

    if message.startswith("Value error, "):
        return message.removeprefix("Value error, ")

    if message.startswith("Assertion failed, "):
        return message.removeprefix("Assertion failed, ")

    if error_type == "missing":
        return f"Поле «{label}» обязательно для заполнения"
    if error_type in {"string_too_short", "too_short"}:
        minimum = context.get("min_length")
        return (
            f"Поле «{label}» должно содержать не менее {minimum} символов"
            if minimum is not None
            else f"Поле «{label}» слишком короткое"
        )
    if error_type in {"string_too_long", "too_long"}:
        maximum = context.get("max_length")
        return (
            f"Поле «{label}» должно содержать не более {maximum} символов"
            if maximum is not None
            else f"Поле «{label}» слишком длинное"
        )
    if error_type in {"int_parsing", "int_type", "float_parsing", "float_type"}:
        return f"Поле «{label}» должно быть числом"
    if error_type in {"bool_parsing", "bool_type"}:
        return f"Поле «{label}» должно быть логическим значением"
    if error_type in {"greater_than_equal", "greater_than"}:
        limit = context.get("ge", context.get("gt"))
        return (
            f"Значение поля «{label}» должно быть не меньше {limit}"
            if limit is not None
            else f"Значение поля «{label}» слишком маленькое"
        )
    if error_type in {"less_than_equal", "less_than"}:
        limit = context.get("le", context.get("lt"))
        return (
            f"Значение поля «{label}» должно быть не больше {limit}"
            if limit is not None
            else f"Значение поля «{label}» слишком большое"
        )
    if error_type in {"literal_error", "enum"}:
        return f"Недопустимое значение поля «{label}»"
    if error_type in {"date_parsing", "date_from_datetime_parsing"}:
        return f"Поле «{label}» должно быть датой в формате ГГГГ-ММ-ДД"
    if error_type in {"datetime_parsing", "datetime_from_date_parsing"}:
        return f"Поле «{label}» содержит некорректную дату и время"
    if error_type in {"uuid_parsing", "uuid_type"}:
        return f"Некорректный идентификатор в поле «{label}»"
    if error_type == "string_type":
        return f"Поле «{label}» должно быть строкой"
    if error_type in {"list_type", "tuple_type"}:
        return f"Поле «{label}» должно быть списком"
    if error_type in {"dict_type", "model_type", "model_attributes_type"}:
        return f"Поле «{label}» заполнено некорректно"
    if error_type == "json_invalid":
        return "Некорректный JSON в запросе"
    if "email" in message.lower():
        return "Укажите корректный адрес электронной почты"

    return f"Некорректное значение поля «{label}»"


def translate_validation_errors(errors: list[dict[str, Any]]) -> str:
    """Собрать уникальные русские сообщения в одну строку."""
    messages: list[str] = []
    for error in errors:
        message = translate_validation_error(error)
        if message not in messages:
            messages.append(message)
    return "; ".join(messages) or "Проверьте правильность заполнения полей"

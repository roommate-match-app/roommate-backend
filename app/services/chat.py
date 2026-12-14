"""Переиспользуемая логика создания совпадения и чата."""

import uuid

from sqlalchemy.orm import Session

from app.db.models import Chat, Match


def get_or_create_match_chat(
    db: Session,
    user_a: uuid.UUID,
    user_b: uuid.UUID,
) -> tuple[Match, Chat, bool]:
    """Вернуть пару ``(match, chat, match_created)`` для двух пользователей.

    Порядок пользователей нормализуется так же, как в ограничении БД
    ``check_match_user_order`` (``user1_id < user2_id``).
    """
    if user_a == user_b:
        raise ValueError("Нельзя создать совпадение пользователя с самим собой")

    first, second = sorted((user_a, user_b))
    match = (
        db.query(Match)
        .filter(Match.user1_id == first, Match.user2_id == second)
        .first()
    )
    match_created = match is None
    if match is None:
        match = Match(user1_id=first, user2_id=second)
        db.add(match)
        db.flush()

    chat = db.query(Chat).filter(Chat.match_id == match.id).first()
    if chat is None:
        chat = Chat(match_id=match.id)
        db.add(chat)
        db.flush()

    return match, chat, match_created

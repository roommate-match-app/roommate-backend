"""Создание системных уведомлений (UC-8)."""

import uuid

from sqlalchemy.orm import Session

from app.db.models import Notification

NOTIFICATION_TYPES = ("like", "match", "message", "application", "review")


def notify(
    db: Session,
    user_id: uuid.UUID,
    type: str,
    body: str,
    chat_id: uuid.UUID | None = None,
) -> Notification:
    """Создать уведомление пользователю.

    ``chat_id`` позволяет фронтенду открыть нужный диалог при нажатии на
    уведомление (например, заявку на подселение).
    """
    notification = Notification(
        user_id=user_id,
        type=type,
        body=body,
        chat_id=chat_id,
    )
    db.add(notification)
    return notification

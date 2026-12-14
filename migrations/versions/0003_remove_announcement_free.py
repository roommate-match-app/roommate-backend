"""Удаление устаревшего поля free у объявлений.

Revision ID: 0003_remove_announcement_free
Revises: 0002_announcement_fields
Create Date: 2026-12-15
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_remove_announcement_free"
down_revision: Union[str, Sequence[str], None] = "0002_announcement_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Убрать старое поле free — тип объявления определяется rental_type."""
    op.drop_column("announcements", "free")


def downgrade() -> None:
    """Вернуть поле free со значением по умолчанию."""
    op.add_column(
        "announcements",
        sa.Column(
            "free",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("TRUE"),
        ),
    )

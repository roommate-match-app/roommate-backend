"""Тип сдаваемого объекта, заголовок и скрытие объявлений.

Revision ID: 0002_announcement_fields
Revises: 0001_initial
Create Date: 2026-12-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_announcement_fields"
down_revision: Union[str, Sequence[str], None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Добавить заголовок, тип объекта, скрытие и разрешить студию."""
    op.add_column("announcements", sa.Column("title", sa.String(length=200), nullable=True))
    op.add_column(
        "announcements",
        sa.Column(
            "rental_type",
            sa.String(length=16),
            nullable=False,
            server_default=sa.text("'room'"),
        ),
    )
    op.add_column(
        "announcements",
        sa.Column(
            "hidden",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("FALSE"),
        ),
    )
    op.drop_constraint("check_announcement_rooms", "announcements", type_="check")
    op.create_check_constraint(
        "check_announcement_rooms", "announcements", "total_rooms >= 0"
    )
    op.create_check_constraint(
        "check_announcement_rental_type",
        "announcements",
        "rental_type IN ('room', 'apartment')",
    )


def downgrade() -> None:
    """Откатить изменения объявлений."""
    op.drop_constraint(
        "check_announcement_rental_type", "announcements", type_="check"
    )
    op.drop_constraint("check_announcement_rooms", "announcements", type_="check")
    op.create_check_constraint(
        "check_announcement_rooms", "announcements", "total_rooms > 0"
    )
    op.drop_column("announcements", "hidden")
    op.drop_column("announcements", "rental_type")
    op.drop_column("announcements", "title")

"""Track reservation retries and index expiration lookups by status and date."""

import sqlalchemy as sa
from alembic import op

revision = "1838ea467ca2"
down_revision = "0d95be68c3a1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "reservation_creations",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("reservation_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reservation_id"], ["reservations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("user_id", "key"),
        sa.UniqueConstraint("reservation_id"),
    )
    op.create_index("ix_reservations_status_created_at", "reservations", ["status", "created_at"])
    op.drop_index("ix_reservations_status", table_name="reservations")


def downgrade() -> None:
    op.create_index("ix_reservations_status", "reservations", ["status"])
    op.drop_index("ix_reservations_status_created_at", table_name="reservations")
    op.drop_table("reservation_creations")

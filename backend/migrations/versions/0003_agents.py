"""Bounded local AI execution history."""

from alembic import op

from app.agent_store import Base

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore a backup to avoid losing agent history")

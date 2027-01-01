"""Add policy decisions and audit transitions without rewriting existing data."""

from alembic import op

from app.security_store import Base

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore a backup to preserve decision history")

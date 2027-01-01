"""Add owner-scoped synthetic resources and lifecycle records."""

from alembic import op

from app.schema_v2 import Base

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Downgrade would discard simulation data. Restore a prior backup instead.")

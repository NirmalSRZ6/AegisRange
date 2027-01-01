from alembic import op

from app.evidence_store import Base

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore from backup to preserve research history")

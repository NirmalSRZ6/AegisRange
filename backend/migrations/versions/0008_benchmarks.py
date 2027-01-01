from alembic import op

from app.bench_store import Base

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore from backup to preserve research history")

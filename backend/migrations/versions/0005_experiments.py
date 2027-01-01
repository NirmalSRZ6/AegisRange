from alembic import op

from app.experiments_store import Base

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore from backup to preserve research history")

from alembic import op

from app.soc_store import Base

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore from backup to preserve research history")

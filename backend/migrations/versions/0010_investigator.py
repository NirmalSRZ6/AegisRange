from alembic import op

from app.investigator_store import Base

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    raise RuntimeError("Restore from backup to preserve research history")

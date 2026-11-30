"""Create the AgriN baseline and add AgriN 3 field workspace storage."""

from alembic import op

from backend.app.database.db import ensure_schema

revision = "20261130_agrin_v3"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    ensure_schema(op.get_bind())


def downgrade():
    raise RuntimeError("This baseline preserves existing data. Restore a database backup to roll back.")

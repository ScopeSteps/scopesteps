"""openid connect identities on users and sessions

Revision ID: 15362169a817
Revises: 1d5be797edf8
Create Date: 2026-11-30 16:18:25.253585
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "15362169a817"
down_revision: str | None = "1d5be797edf8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Nullable, with no backfill: an account is linked at its first sign-in through the provider
    # (ADR 0033). Unique constraints treat nulls as distinct on SQLite and Postgres alike, so
    # unlinked accounts do not collide.
    with op.batch_alter_table("identity_sessions", schema=None) as batch_op:
        batch_op.add_column(sa.Column("idp_id_token", sa.Text(), nullable=True))

    with op.batch_alter_table("identity_users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("idp_issuer", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("idp_subject", sa.String(length=255), nullable=True))
        batch_op.create_unique_constraint(
            batch_op.f("uq_identity_users_idp_issuer_idp_subject"), ["idp_issuer", "idp_subject"]
        )


def downgrade() -> None:
    with op.batch_alter_table("identity_users", schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f("uq_identity_users_idp_issuer_idp_subject"), type_="unique"
        )
        batch_op.drop_column("idp_subject")
        batch_op.drop_column("idp_issuer")

    with op.batch_alter_table("identity_sessions", schema=None) as batch_op:
        batch_op.drop_column("idp_id_token")

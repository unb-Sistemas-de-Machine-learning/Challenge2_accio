"""quantidade e unidade; remove validade e confirmado do produto

Revision ID: 18a5f3c7293f
Revises: ea65cd3f9a0c
Create Date: 2026-11-30 20:31:45.181022

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "18a5f3c7293f"
down_revision: Union[str, Sequence[str], None] = "ea65cd3f9a0c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Enum compartilhado por duas tabelas: criado e removido explicitamente.
unidade = postgresql.ENUM("UN", "G", "ML", name="unidade", create_type=False)


def upgrade() -> None:
    """Upgrade schema."""
    unidade.create(op.get_bind(), checkfirst=True)

    op.add_column(
        "armazem_produto",
        sa.Column("quantidade", sa.Numeric(precision=10, scale=3), nullable=False),
    )
    op.add_column("armazem_produto", sa.Column("unidade", unidade, nullable=False))
    op.create_check_constraint(
        "ck_armazem_produto_quantidade", "armazem_produto", "quantidade > 0"
    )

    op.add_column(
        "receita_produto",
        sa.Column("quantidade", sa.Numeric(precision=10, scale=3), nullable=False),
    )
    op.add_column("receita_produto", sa.Column("unidade", unidade, nullable=False))
    op.create_check_constraint(
        "ck_receita_produto_quantidade", "receita_produto", "quantidade > 0"
    )

    op.drop_column("produto", "validade")
    op.drop_column("produto", "confirmado")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column(
        "produto",
        sa.Column(
            "confirmado", sa.BOOLEAN(), nullable=False, server_default=sa.false()
        ),
    )
    op.add_column("produto", sa.Column("validade", sa.DATE(), nullable=True))

    op.drop_constraint(
        "ck_receita_produto_quantidade", "receita_produto", type_="check"
    )
    op.drop_column("receita_produto", "unidade")
    op.drop_column("receita_produto", "quantidade")

    op.drop_constraint(
        "ck_armazem_produto_quantidade", "armazem_produto", type_="check"
    )
    op.drop_column("armazem_produto", "unidade")
    op.drop_column("armazem_produto", "quantidade")

    unidade.drop(op.get_bind(), checkfirst=True)

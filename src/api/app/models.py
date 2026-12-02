import enum
from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum, Float, ForeignKey, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Dificuldade(enum.Enum):
    facil = "facil"
    media = "media"
    dificil = "dificil"


class Unidade(enum.Enum):
    UN = "UN"  # unidade
    G = "G"  # gramas
    ML = "ML"  # mililitros


class Armazem(Base):
    __tablename__ = "armazem"

    usuario: Mapped[str] = mapped_column(String(100), primary_key=True)


class Produto(Base):
    __tablename__ = "produto"

    nome: Mapped[str] = mapped_column(String(200), primary_key=True)


class ArmazemProduto(Base):  # TEM (armazem e produto)
    __tablename__ = "armazem_produto"
    __table_args__ = (
        CheckConstraint("quantidade > 0", name="ck_armazem_produto_quantidade"),
    )

    armazem_usuario: Mapped[str] = mapped_column(
        ForeignKey("armazem.usuario"), primary_key=True
    )
    produto_nome: Mapped[str] = mapped_column(
        ForeignKey("produto.nome"), primary_key=True
    )
    quantidade: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    unidade: Mapped[Unidade] = mapped_column(Enum(Unidade, name="unidade"))


class Receita(Base):
    __tablename__ = "receita"

    nome: Mapped[str] = mapped_column(String(200), primary_key=True)
    dificuldade: Mapped[Dificuldade] = mapped_column(Enum(Dificuldade))
    tempo: Mapped[float] = mapped_column(Float)


class ReceitaProduto(Base):  # TEM (receita e produto)
    __tablename__ = "receita_produto"
    __table_args__ = (
        CheckConstraint("quantidade > 0", name="ck_receita_produto_quantidade"),
    )

    receita_nome: Mapped[str] = mapped_column(
        ForeignKey("receita.nome"), primary_key=True
    )
    produto_nome: Mapped[str] = mapped_column(
        ForeignKey("produto.nome"), primary_key=True
    )
    quantidade: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    unidade: Mapped[Unidade] = mapped_column(Enum(Unidade, name="unidade"))

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Lote(Base):
    __tablename__ = "lotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    unidade: Mapped[str] = mapped_column(String(80), nullable=False, default="Itapeva - MG")
    especie: Mapped[str] = mapped_column(String(60), nullable=False, default="Tilápia")
    saldo_vivo_estimado_kg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    encomendas_comprometidas_kg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    racao_acumulada_kg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    custo_estimado_brl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    registros: Mapped[list["RegistroManejo"]] = relationship(
        "RegistroManejo",
        back_populates="lote",
        cascade="all, delete-orphan",
    )


class RegistroManejo(Base):
    __tablename__ = "registros_manejo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cliente_uuid: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)
    lote_id: Mapped[int] = mapped_column(Integer, ForeignKey("lotes.id"), nullable=False, index=True)
    operador: Mapped[str] = mapped_column(String(100), nullable=False)
    racao_fornecida_kg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    encomenda_kg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    custo_operacional_brl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    observacao: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    sincronizado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    lote: Mapped["Lote"] = relationship("Lote", back_populates="registros")

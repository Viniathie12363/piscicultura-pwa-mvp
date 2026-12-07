from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ManejoCreate(BaseModel):
    lote_id: int = Field(..., gt=0, description="Identificador do lote ativo")
    operador: str = Field(..., min_length=2, max_length=100, description="Nome do operador")
    racao_fornecida_kg: float = Field(..., ge=0.0, le=5000.0, description="Ração fornecida em kg")
    encomenda_kg: float = Field(..., ge=0.0, le=20000.0, description="Encomenda vinculada em kg")
    custo_operacional_brl: float = Field(..., ge=0.0, le=500000.0, description="Custo operacional em R$")
    observacao: str = Field(default="", max_length=240)
    cliente_uuid: str | None = Field(default=None, max_length=64)

    @field_validator("operador")
    @classmethod
    def validar_operador(cls, value: str) -> str:
        limpo = value.strip()
        if not limpo:
            raise ValueError("Problema: nome do operador vazio. Como corrigir: informe o nome do responsável pelo manejo.")
        return limpo

    @field_validator("racao_fornecida_kg", "encomenda_kg", "custo_operacional_brl")
    @classmethod
    def validar_valores_positivos(cls, value: float) -> float:
        if value < 0:
            raise ValueError("Problema: valor negativo informado. Como corrigir: digite um número igual ou maior que zero.")
        return round(float(value), 2)


class ManejoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_uuid: str | None
    lote_id: int
    operador: str
    racao_fornecida_kg: float
    encomenda_kg: float
    custo_operacional_brl: float
    observacao: str
    sincronizado: bool
    criado_em: datetime


class AlertaDisponibilidade(BaseModel):
    nivel: str  # "OK" | "ATENCAO" | "EXCEDIDO"
    icone: str
    titulo: str
    mensagem: str


class LoteResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    unidade: str
    especie: str
    saldo_vivo_estimado_kg: float
    encomendas_comprometidas_kg: float
    disponibilidade_estimada_kg: float
    racao_acumulada_kg: float
    custo_estimado_brl: float
    alerta: AlertaDisponibilidade


class SyncBatchRequest(BaseModel):
    itens: list[ManejoCreate] = Field(default_factory=list, max_length=100)


class SyncBatchResponse(BaseModel):
    sincronizados: list[ManejoResponse]
    total_sincronizados: int

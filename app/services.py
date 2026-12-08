from sqlalchemy.orm import Session
from .models import Lote, RegistroManejo
from .schemas import AlertaDisponibilidade, LoteResumo, ManejoCreate


def calcular_disponibilidade(saldo_vivo_kg: float, encomendas_kg: float) -> float:
    return round(saldo_vivo_kg - encomendas_kg, 2)


def avaliar_alerta_disponibilidade(saldo_vivo_kg: float, encomendas_kg: float) -> AlertaDisponibilidade:
    disponivel = calcular_disponibilidade(saldo_vivo_kg, encomendas_kg)
    if encomendas_kg > saldo_vivo_kg:
        excesso = round(encomendas_kg - saldo_vivo_kg, 2)
        return AlertaDisponibilidade(
            nivel="EXCEDIDO",
            icone="⚠️",
            titulo="ALERTA: Encomenda acima da disponibilidade",
            mensagem=(
                f"Encomendas ({encomendas_kg:.2f} kg) superam o saldo vivo estimado ({saldo_vivo_kg:.2f} kg) "
                f"em {excesso:.2f} kg (saldo líquido: {disponivel:.2f} kg). Ajuste a encomenda ou confirme novo lote."
            ),
        )
    if disponivel <= round(saldo_vivo_kg * 0.15, 2) and saldo_vivo_kg > 0:
        return AlertaDisponibilidade(
            nivel="ATENCAO",
            icone="⚡",
            titulo="Atenção: Margem de disponibilidade reduzida",
            mensagem=(
                f"Restam {disponivel:.2f} kg disponíveis após encomendas de {encomendas_kg:.2f} kg. "
                "Verifique novas entregas antes de fechar pedidos."
            ),
        )
    return AlertaDisponibilidade(
        nivel="OK",
        icone="✅",
        titulo="Disponibilidade dentro do limite",
        mensagem=f"Saldo líquido disponível de {disponivel:.2f} kg para novas encomendas.",
    )


def montar_resumo_lote(lote: Lote) -> LoteResumo:
    disponivel = calcular_disponibilidade(lote.saldo_vivo_estimado_kg, lote.encomendas_comprometidas_kg)
    alerta = avaliar_alerta_disponibilidade(lote.saldo_vivo_estimado_kg, lote.encomendas_comprometidas_kg)
    return LoteResumo(
        id=lote.id,
        codigo=lote.codigo,
        unidade=lote.unidade,
        especie=lote.especie,
        saldo_vivo_estimado_kg=round(lote.saldo_vivo_estimado_kg, 2),
        encomendas_comprometidas_kg=round(lote.encomendas_comprometidas_kg, 2),
        disponibilidade_estimada_kg=disponivel,
        racao_acumulada_kg=round(lote.racao_acumulada_kg, 2),
        custo_estimado_brl=round(lote.custo_estimado_brl, 2),
        alerta=alerta,
    )


def seed_dados_ficticios(db: Session) -> None:
    if db.query(Lote).count() > 0:
        return

    lotes_iniciais = [
        Lote(
            codigo="LOTE-ITP-01",
            unidade="Itapeva - MG",
            especie="Tilápia",
            saldo_vivo_estimado_kg=420.0,
            encomendas_comprometidas_kg=180.0,
            racao_acumulada_kg=310.5,
            custo_estimado_brl=4850.0,
        ),
        Lote(
            codigo="LOTE-ITP-02",
            unidade="Itapeva - MG",
            especie="Tilápia",
            saldo_vivo_estimado_kg=290.0,
            encomendas_comprometidas_kg=260.0,
            racao_acumulada_kg=215.0,
            custo_estimado_brl=3420.0,
        ),
    ]
    db.add_all(lotes_iniciais)
    db.commit()


def registrar_manejo_e_encomenda(db: Session, payload: ManejoCreate) -> RegistroManejo:
    if payload.cliente_uuid:
        existente = db.query(RegistroManejo).filter(RegistroManejo.cliente_uuid == payload.cliente_uuid).first()
        if existente:
            return existente

    lote = db.query(Lote).filter(Lote.id == payload.lote_id).first()
    if not lote:
        raise LookupError("Problema: lote informado não foi encontrado. Como corrigir: selecione um lote ativo válido.")

    registro = RegistroManejo(
        cliente_uuid=payload.cliente_uuid,
        lote_id=lote.id,
        operador=payload.operador,
        racao_fornecida_kg=payload.racao_fornecida_kg,
        encomenda_kg=payload.encomenda_kg,
        custo_operacional_brl=payload.custo_operacional_brl,
        observacao=payload.observacao.strip(),
        sincronizado=True,
    )

    lote.racao_acumulada_kg = round(lote.racao_acumulada_kg + payload.racao_fornecida_kg, 2)
    lote.encomendas_comprometidas_kg = round(lote.encomendas_comprometidas_kg + payload.encomenda_kg, 2)
    lote.custo_estimado_brl = round(lote.custo_estimado_brl + payload.custo_operacional_brl, 2)

    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro

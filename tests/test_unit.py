import pytest
from pydantic import ValidationError
from app.schemas import ManejoCreate
from app.services import avaliar_alerta_disponibilidade, calcular_disponibilidade


def test_calculo_disponibilidade():
    assert calcular_disponibilidade(420.0, 180.0) == 240.0
    assert calcular_disponibilidade(290.0, 310.0) == -20.0


def test_alerta_excesso_encomenda_possui_texto_e_icone():
    alerta = avaliar_alerta_disponibilidade(290.0, 320.0)
    assert alerta.nivel == "EXCEDIDO"
    assert alerta.icone != ""
    assert "320.00 kg" in alerta.mensagem
    assert "290.00 kg" in alerta.mensagem


def test_validacao_pydantic_rejeita_operador_vazio():
    with pytest.raises(ValidationError) as exc:
        ManejoCreate(
            lote_id=1,
            operador="   ",
            racao_fornecida_kg=10.0,
            encomenda_kg=5.0,
            custo_operacional_brl=120.0,
        )
    assert "Problema:" in str(exc.value)

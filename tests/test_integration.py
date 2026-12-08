from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app
from app.services import seed_dados_ficticios


def criar_cliente_teste():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        seed_dados_ficticios(db)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_fluxo_manejo_alerta_e_sincronizacao_idempotente():
    client = criar_cliente_teste()

    resp_lotes = client.get("/api/lotes")
    assert resp_lotes.status_code == 200
    lotes = resp_lotes.json()
    assert len(lotes) == 2

    lote_2 = next(l for l in lotes if l["codigo"] == "LOTE-ITP-02")
    assert lote_2["alerta"]["nivel"] == "ATENCAO"

    payload = {
        "cliente_uuid": "uuid-teste-001",
        "lote_id": lote_2["id"],
        "operador": "José Carlos",
        "racao_fornecida_kg": 15.0,
        "encomenda_kg": 50.0,
        "custo_operacional_brl": 250.0,
        "observacao": "Registro via fila offline",
    }

    resp_sync_1 = client.post("/api/sync/manejos", json={"itens": [payload]})
    assert resp_sync_1.status_code == 200
    assert resp_sync_1.json()["total_sincronizados"] == 1

    resp_sync_2 = client.post("/api/sync/manejos", json={"itens": [payload]})
    assert resp_sync_2.status_code == 200
    assert resp_sync_2.json()["total_sincronizados"] == 1

    lotes_atualizados = client.get("/api/lotes").json()
    lote_2_pos = next(l for l in lotes_atualizados if l["codigo"] == "LOTE-ITP-02")
    assert lote_2_pos["encomendas_comprometidas_kg"] == 310.0
    assert lote_2_pos["alerta"]["nivel"] == "EXCEDIDO"
    assert lote_2_pos["alerta"]["icone"] != ""

    app.dependency_overrides.clear()

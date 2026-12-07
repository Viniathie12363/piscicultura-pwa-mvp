from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from .database import Base, SessionLocal, engine, get_db
from .models import Lote, RegistroManejo
from .schemas import LoteResumo, ManejoCreate, ManejoResponse, SyncBatchRequest, SyncBatchResponse
from .services import montar_resumo_lote, registrar_manejo_e_encomenda, seed_dados_ficticios

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_dados_ficticios(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Piscicultura PWA MVP - Itapeva MG",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    primeiro_erro = exc.errors()[0] if exc.errors() else {}
    msg = primeiro_erro.get("msg", "")
    limpa = msg.replace("Value error, ", "").strip()
    if not limpa.startswith("Problema:"):
        campo = " -> ".join(str(p) for p in primeiro_erro.get("loc", []) if p != "body")
        limpa = (
            f"Problema: dado inválido no campo '{campo or 'formulário'}'. "
            "Como corrigir: revise os valores numéricos e obrigatórios antes de salvar."
        )
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, content={"detail": limpa})


@app.exception_handler(Exception)
async def generic_exception_handler(_: Request, __: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": (
                "Problema: não foi possível concluir a operação agora. "
                "Como corrigir: tente novamente ou salve o registro na fila offline."
            )
        },
    )


@app.get("/api/health")
def health_check():
    return {"status": "ok", "unidade": "Itapeva - MG"}


@app.get("/api/lotes", response_model=list[LoteResumo])
def listar_lotes(db: Session = Depends(get_db)):
    lotes = db.query(Lote).order_by(Lote.id.asc()).all()
    return [montar_resumo_lote(lote) for lote in lotes]


@app.post("/api/manejos", response_model=ManejoResponse, status_code=status.HTTP_201_CREATED)
def criar_manejo(payload: ManejoCreate, db: Session = Depends(get_db)):
    try:
        return registrar_manejo_e_encomenda(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.post("/api/sync/manejos", response_model=SyncBatchResponse)
def sincronizar_manejos(batch: SyncBatchRequest, db: Session = Depends(get_db)):
    sincronizados: list[ManejoResponse] = []
    for item in batch.itens:
        try:
            registro = registrar_manejo_e_encomenda(db, item)
            sincronizados.append(ManejoResponse.model_validate(registro))
        except LookupError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return SyncBatchResponse(sincronizados=sincronizados, total_sincronizados=len(sincronizados))


@app.get("/api/manejos", response_model=list[ManejoResponse])
def listar_manejos(db: Session = Depends(get_db)):
    return db.query(RegistroManejo).order_by(RegistroManejo.id.desc()).limit(30).all()


if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/")
    def index():
        return FileResponse(WEB_DIR / "index.html")

    @app.get("/sw.js")
    def service_worker():
        return FileResponse(WEB_DIR / "sw.js", media_type="application/javascript")

    @app.get("/manifest.webmanifest")
    def manifest():
        return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json")

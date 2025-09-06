from fastapi import FastAPI
from app.api.routes import router as api_router
from app.core.config import settings

app = FastAPI(
    title="API Simulação de Contrato + E-mail",
    version="0.1.0",
    description="Dados mockados no repositório; pronto para plugar SQL Server.",
    contact={"name": "Equipe", "email": settings.email_from},
)

@app.get("/health")
def health():
    return {"status": "ok", "env": settings.app_env}

app.include_router(api_router)

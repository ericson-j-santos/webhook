from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.domain.models import SimulationRequest, SimulationResult, EmailRequest, Contract
from app.services.simulation_service import SimulationService
from app.services.email_service import EmailService
from app.infra.repositories import get_contract_repository, ContractRepository
from app.core.config import settings

router = APIRouter()

@router.post("/simulate", response_model=SimulationResult, tags=["Simulação"])
def simulate(payload: SimulationRequest, repo: ContractRepository = Depends(get_contract_repository)):
    service = SimulationService(repo)
    result = service.simulate(payload)
    return result

@router.post("/email/send", tags=["E-mail"])
def send_email(payload: EmailRequest):
    mailer = EmailService()
    try:
        msg_id = mailer.send_email(payload)
        return {"ok": True, "message_id": msg_id}
    except Exception as ex:
        raise HTTPException(status_code=500, detail=str(ex))

@router.get("/contracts", response_model=List[Contract], tags=["Contratos"])
def list_contracts(repo: ContractRepository = Depends(get_contract_repository)):
    return repo.list_contracts()

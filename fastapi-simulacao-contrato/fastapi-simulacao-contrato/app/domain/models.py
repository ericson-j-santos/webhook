from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal, List
from datetime import date

ProductType = Literal["CONSIGNADO", "CARTAO", "FGTS"]

class Contract(BaseModel):
    id: str
    cpf: str
    product: ProductType
    principal: float
    annual_rate: float
    term_months: int
    status: Literal["ATIVO", "QUITADO", "ATRASO"]
    created_at: date

class SimulationRequest(BaseModel):
    cpf: str = Field(..., description="CPF do cliente (apenas dígitos)")
    product: ProductType = "CONSIGNADO"
    principal: float = Field(..., gt=0)
    term_months: int = Field(..., gt=0, le=120)
    annual_rate: float = Field(..., gt=0, description="Taxa anual em %")
    customer_score: int = Field(..., ge=0, le=1000)

class SimulationBreakdown(BaseModel):
    monthly_rate: float
    base_installment: float
    risk_adjustment: float
    insurance_fee: float
    iof_tax: float
    final_installment: float
    total_amount: float
    eligibility: Literal["APROVADO", "REPROVADO"]
    reason: Optional[str] = None

class SimulationResult(BaseModel):
    request: SimulationRequest
    breakdown: SimulationBreakdown

class EmailRequest(BaseModel):
    to: EmailStr
    subject: str
    body: str
    simulate_only: bool = True
    cc: Optional[List[EmailStr]] = None
    bcc: Optional[List[EmailStr]] = None

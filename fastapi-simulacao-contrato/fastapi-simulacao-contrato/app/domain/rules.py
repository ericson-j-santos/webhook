import math
from app.domain.models import SimulationRequest, SimulationBreakdown

def pmt(monthly_rate: float, n: int, pv: float) -> float:
    if monthly_rate == 0:
        return pv / n
    return (pv * monthly_rate) / (1 - (1 + monthly_rate) ** (-n))

def simulate_rules(req: SimulationRequest) -> SimulationBreakdown:
    monthly_rate = (req.annual_rate / 100) / 12.0

    base_installment = pmt(monthly_rate, req.term_months, req.principal)

    # Ajuste de risco: quanto menor o score, maior o spread
    if req.customer_score >= 800:
        risk_spread = -0.002  # desconto
    elif req.customer_score >= 600:
        risk_spread = 0.0
    else:
        risk_spread = 0.004  # acréscimo

    # Seguro embutido por produto (exemplo simplificado)
    insurance_fee = {
        "CONSIGNADO": 6.90,
        "CARTAO": 9.90,
        "FGTS": 4.90,
    }[req.product]

    # IOF simplificado (exemplo): 0.38% fixo + 0.0082% a.d. (aprox por mês)
    iof = req.principal * (0.0038 + 0.000082 * req.term_months)

    risk_adjustment = base_installment * risk_spread
    final_installment = base_installment + risk_adjustment + insurance_fee + (iof / req.term_months)
    total_amount = final_installment * req.term_months

    # Elegibilidade simples
    if req.customer_score < 450:
        eligibility = "REPROVADO"
        reason = "Score insuficiente"
    elif req.principal > 200000:
        eligibility = "REPROVADO"
        reason = "Acima do limite de política"
    else:
        eligibility = "APROVADO"
        reason = None

    return SimulationBreakdown(
        monthly_rate=monthly_rate,
        base_installment=round(base_installment, 2),
        risk_adjustment=round(risk_adjustment, 2),
        insurance_fee=round(insurance_fee, 2),
        iof_tax=round(iof, 2),
        final_installment=round(final_installment, 2),
        total_amount=round(total_amount, 2),
        eligibility=eligibility,
        reason=reason,
    )

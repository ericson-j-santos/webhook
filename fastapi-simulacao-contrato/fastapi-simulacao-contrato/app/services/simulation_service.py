from app.domain.models import SimulationRequest, SimulationResult
from app.domain.rules import simulate_rules
from app.infra.repositories import ContractRepository

class SimulationService:
    def __init__(self, repo: ContractRepository):
        self.repo = repo

    def simulate(self, req: SimulationRequest) -> SimulationResult:
        # opcional: consultar contratos existentes do CPF para ajustar política
        existing = self.repo.get_by_cpf(req.cpf)
        # exemplo: se já tem 3+ contratos ativos → reprovado por política
        if sum(1 for c in existing if c.status == "ATIVO") >= 3:
            br = simulate_rules(req)
            br.eligibility = "REPROVADO"
            br.reason = "Excesso de contratos ativos"
            return SimulationResult(request=req, breakdown=br)

        br = simulate_rules(req)
        return SimulationResult(request=req, breakdown=br)

from typing import Protocol, List
from functools import lru_cache
import json, os
from app.domain.models import Contract
from app.core.config import settings

class ContractRepository(Protocol):
    def list_contracts(self) -> List[Contract]: ...
    def get_by_cpf(self, cpf: str) -> List[Contract]: ...

class FakeContractRepository:
    def __init__(self, seed_path: str):
        self._contracts: List[Contract] = []
        with open(seed_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
            for c in raw["contracts"]:
                self._contracts.append(Contract(**c))

    def list_contracts(self) -> List[Contract]:
        return self._contracts

    def get_by_cpf(self, cpf: str) -> List[Contract]:
        return [c for c in self._contracts if c.cpf == cpf]

# Placeholder para futura implementação com SQL Server
class SqlServerContractRepository:
    def __init__(self, dsn: str):
        self._dsn = dsn

    def list_contracts(self) -> List[Contract]:
        # TODO: implementar consulta real (pyodbc/SQLAlchemy)
        raise NotImplementedError("Conectar ao SQL Server e implementar consulta. DSN atual: %s" % self._dsn)

    def get_by_cpf(self, cpf: str) -> List[Contract]:
        # TODO: implementar consulta real
        raise NotImplementedError("Conectar ao SQL Server e implementar consulta. DSN atual: %s" % self._dsn)

@lru_cache
def get_contract_repository() -> ContractRepository:
    seed = os.path.join(os.path.dirname(__file__), "..", "data", "seed.json")
    return FakeContractRepository(seed)

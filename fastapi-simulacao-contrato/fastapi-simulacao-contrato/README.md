# [Python/FastAPI] API de Simulação de Contrato + Envio de E-mail (Mock SQL)

**Status**: DEV (dados simulados). Pronto para plugar em SQL Server via `SqlServerContractRepository` (placeholder).

## Como rodar (DEV)
1. Crie e ative um venv (opcional)
2. `pip install -r requirements.txt`
3. `uvicorn app.main:app --reload`
4. Abra `http://127.0.0.1:8000/docs`

## Variáveis (.env)
Copie `.env.sample` para `.env` e ajuste se quiser testar SMTP real.
- `APP_ENV=dev`
- `SMTP_HOST=localhost`
- `SMTP_PORT=1025`
- `SMTP_USERNAME=` (opcional)
- `SMTP_PASSWORD=` (opcional)
- `EMAIL_FROM=no-reply@example.com`

## Endpoints principais
- `POST /simulate` – calcula parcelas e regras de elegibilidade
- `POST /email/send` – envia e-mail (mock por padrão)
- `GET  /contracts` – lista contratos (mockados)
- `GET  /health` – verificação de saúde

## Trocar mock por SQL Server
1. Instale `pyodbc` e o driver ODBC MSSQL (ou use `mssql+pyodbc` via SQLAlchemy).
2. Preencha `SqlServerContractRepository` (arquivo `app/infra/repositories.py`).
3. Ajuste `settings.DB_DSN` no `.env` (ex.: `mssql+pyodbc://user:pwd@server/db?driver=ODBC+Driver+18+for+SQL+Server`).
4. Em `app/main.py`, troque `FakeContractRepository` por `SqlServerContractRepository`.

## Licença
MIT

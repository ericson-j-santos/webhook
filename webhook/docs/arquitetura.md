# Arquitetura — Power Automate + Python (Visão 1.0)

## 1. Contexto & Objetivo

Este documento descreve a arquitetura lógica da solução que integra serviços Python com Power Automate/Teams. O foco é: confiabilidade de envio/retorno de Cards, governança de segredos (LGPD), observabilidade e releases auditáveis.

## 2. Visão Geral (macro)

- **Aplicação Python**: validação de payloads, throttle, fila (opcional), posting para webhook do Teams.
- **Power Automate (Flow)**: recebe/gera Adaptive Card, orquestra aprovações e retorna status.
- **Observabilidade**: logs estruturados (JSON), métricas mínimas, trilha de auditoria sem PII.

## 3. Diagrama de Fluxo (alto nível)

```mermaid
flowchart LR
    A[Cliente/Serviço Python] -->|POST card| B((Teams Webhook))
    B --> C[Power Automate Flow]
    C -->|Render Card| D[Usuário/Approver no Teams]
    D -->|Ação no Card| C
    C -->|Callback/Atualiza estado| A
    A -->|Logs/Telemetria| E[(Storage/Log Sink)]
```

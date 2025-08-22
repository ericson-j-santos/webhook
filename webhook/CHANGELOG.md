# Changelog

## [1.0.0] - 2025-08-21

### Added

- Estrutura base do repositório com governança (README, .gitignore blindado)
- Pipeline CI mínimo (lint, testes, SBOM)
- Templates de PR e documentação inicial de arquitetura
- Diretórios padrão: `src/`, `flows-src/`, `requests/`, `docs/`, `releases/`

### Security

- Política de segredos (LGPD by design) com `.env.example` e bloqueio de `.env` via .gitignore
- Guidance para não versionar binários/exports fora de `/releases`

> Próximos incrementos sugeridos:
>
> - Validação de schema dos JSONs de card/flow
> - Gates de qualidade mais rígidos (mypy estrito, cobertura mínima enforced)
> - Assinatura de artefatos e publicação de release automatizada

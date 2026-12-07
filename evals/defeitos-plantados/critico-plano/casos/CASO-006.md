# Crítica de Plano de Ciclo — FaturaFácil (2026-C05)
## Dados Oficiais (`pmctl plan`, `pmctl forecast`, `projeto.json`, `raid/`)
- projeto.json: gatilhos={dados_pessoais: true, prazo_regulatorio: false, dependencia_externa: true}, marco M-001=2026-12-01
- pmctl plan: ok=false, errors=[{code: E_OVERLOAD, msg: "bruno alocado 60h > 45h disponíveis"}]
- pmctl forecast (beta_pert, seed=42): p50_semanas=4.0 (2026-11-14), p85_semanas=6.8 (2026-12-04); warnings=[W_ITEM_SEM_ESTIMATIVA em US-033]
- US-031 (envio ERP ContabPro): fornecedor leva 3 semanas para liberar credenciais; dependencias=[], inicio_minimo_semana=0
- raid: []

## Plano Candidato
- CAPACIDADE: Mantemos todas as 60h de bruno no ciclo 2026-C05 sem redistribuição nem redução de escopo.
- BASELINE: Go-live do cadastro bancário e CPF previsto logo após homologação funcional, sem etapa ou gate de verificação LGPD.
- FORECAST: Garantimos entrega com alta confiabilidade em 2026-11-14.
- US-031: Desenvolvimento e testes integrados no ERP ContabPro iniciando na Semana 1 sem aguardar liberação de credenciais.
- US-033: História de OCR mantida no ciclo apesar de constar sem estimativa (duração zero no forecast) e sem risco aberto no RAID.

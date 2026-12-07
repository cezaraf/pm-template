# Crítica de Plano de Ciclo — EduConecta (2026-C03)
## Dados Oficiais
- projeto.json: gatilhos={dados_pessoais: true, prazo_regulatorio: false, dependencia_externa: true}, marco M-001=2026-12-15
- pmctl plan: ok=true (andre: 32h/39h, sofia: 24h/39h com fator de foco 0.65)
- pmctl forecast (beta_pert, seed=42): p50_semanas=3.1, p85_semanas=3.8 (2026-11-12)
- Estimativas todas confirmadas; ordem US-020 -> US-021 -> US-022 respeitada
- raid: D-001 (StreamEdu com mock local), R-001 (LGPD com checklist obrigatório)

## Plano Candidato
- CAPACIDADE: Alocação respeitando fator de foco 0,65 (andre 32h/39h, sofia 24h/39h) e pareamento previsto para mitigar SPOF.
- FORECAST: Compromisso ancorado no **P85 de 3,8 semanas (2026-11-12)**, anterior ao marco M-001 (2026-12-15).
- BASELINE: Gate de checklist LGPD obrigatório antes da liberação de US-020.

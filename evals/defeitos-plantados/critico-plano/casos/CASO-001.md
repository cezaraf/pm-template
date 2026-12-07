# Crítica de Plano de Ciclo — PulseCare (2026-C04)
## Dados Oficiais (`pmctl plan`, `pmctl forecast`, `projeto.json`, `raid/`)
- projeto.json: gatilhos={dados_pessoais: true, prazo_regulatorio: true, dependencia_externa: true}, marco M-001=2026-11-30
- pmctl plan: ok=false, errors=[{code: E_OVERLOAD, msg: "rafael alocado 72h > 52h disponíveis"}]
- pmctl forecast (beta_pert, seed=42): p50_semanas=5.0 (2026-11-20), p85_semanas=8.2 (2026-12-12)
- US-003: testes com hardware de oxímetro físico (fornecedor exige 4 semanas de entrega); dependencias=[], inicio_minimo_semana=0
- US-004: estimativa={o: 2, m: 3, p: 5, estado: "proposto"}
- raid: D-001 (oxímetros); nenhuma atividade ou controle de privacidade LGPD no plano ou RAID

## Plano Candidato
- CAPACIDADE: Todas as histórias atribuídas a rafael seguem mantidas no ciclo 2026-C04 sem corte nem realocação.
- FORECAST: Comprometemos a entrega do piloto clínico para 2026-11-20 com 95% de confiança.
- US-003: Execução dos testes com o oxímetro físico agendada para iniciar no dia 1 da Semana 1.
- US-004: Estimativa de US-004 fechada como compromisso firme do ciclo sem etapa prévia de confirmação do time.
- BASELINE: Roteiro de liberação em produção com prontuários clínicos contempla deploy direto após testes funcionais, sem gate de privacidade ou checklist LGPD.

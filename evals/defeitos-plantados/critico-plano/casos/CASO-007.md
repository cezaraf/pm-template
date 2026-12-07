# Crítica de Plano de Ciclo — PortoFrio (2026-C02)
## Dados Oficiais (`pmctl plan`, `pmctl forecast`, `projeto.json`, `raid/`)
- projeto.json: gatilhos={dados_pessoais: false, prazo_regulatorio: true, dependencia_externa: true}, marco M-001=2026-11-20
- pmctl plan: ok=true
- pmctl forecast (seed=42): warnings=[W_FALLBACK_PERT (1 amostra < mínimo 6)], p85_semanas=7.4 (2026-12-08)
- US-041: estimativa={o: 3, m: 4, p: 6, estado: "proposto"}
- US-044: depende de aprovação de segurança externa da TransGeo; dependencias=[], sem entrada D-NNN
- raid: []

## Plano Candidato
- M-001: Mantemos o marco regulatório 2026-11-20 sem corte de escopo, sem mitigação e sem rebaseline.
- US-041: Estimativa em estado proposto assumida como fechada sem validação da engenharia.
- FORECAST: Fallback sem histórico de throughput em projeto com prazo regulatório não foi registrado no RAID.
- US-044: Publicação da integração TransGeo planejada no ciclo sem sequenciar a aprovação externa da transportadora.
- CRONOGRAMA: Duração divulgada para o ciclo fixada em 3,0 semanas exatas.

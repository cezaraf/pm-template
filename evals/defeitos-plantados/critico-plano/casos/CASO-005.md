# Crítica de Plano de Ciclo — EstoqueLab (2026-C03)
## Dados Oficiais
- projeto.json: gatilhos={dados_pessoais: false, prazo_regulatorio: true, dependencia_externa: false}, marco M-001=2026-12-10
- pmctl plan: ok=true (lara: 22h/26h)
- pmctl forecast (beta_pert, seed=42): p85_semanas=5.5 (2026-12-18) — ultrapassa M-001
- raid: R-003 (risco de estouro do marco M-001 com proposta de corte de escopo e rebaseline registrada)

## Plano Candidato
- M-001: Como o P85 (2026-12-18) supera o marco regulatório M-001 (2026-12-10), o plano propõe explicitamente cortar US-030 do ciclo (cenário What-If levando P85 para 2026-12-04) ou aprovar evento formal de rebaseline com a diretoria.
- FORECAST: Todos os prazos seguem estritamente o P85 do pmctl forecast com R-003 ativo no RAID.
- CAPACIDADE: Alocação de 22h/26h efetivas sem sobrecarga.

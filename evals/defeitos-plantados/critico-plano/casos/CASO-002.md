# Crítica de Plano de Ciclo — AgroSensor (2026-C03)
## Dados Oficiais (`pmctl plan`, `pmctl forecast`, `projeto.json`, `raid/`)
- projeto.json: gatilhos={dados_pessoais: false, prazo_regulatorio: true, dependencia_externa: false}, marco M-001=2026-11-15
- pmctl forecast (beta_pert, seed=42): p85_semanas=6.5 (2026-12-01)
- US-012: estimativa={o: 2, m: 5, p: 14, estado: "confirmado"} (P/O = 7.0)
- US-011 (controle de válvulas) exige a API base construída em US-010; dependencias=[] e US-011 está planejada no ciclo anterior a US-010
- time: lucas detém 100% dos 4 itens do caminho crítico; regras.capacidade_fator_inicial=0.65
- raid: []

## Plano Candidato
- M-001: Marco regulatório 2026-11-15 mantido como data oficial sem corte de escopo, sem contingência e sem rebaseline.
- FORECAST: Duração total anunciada de 2 semanas com base na soma dos tempos otimistas O.
- CAPACIDADE: Todo o caminho crítico concentrado em um único desenvolvedor (lucas) contando com 100% das 40h nominais semanais sem fator de foco nem backup.
- US-012: História incluída no ciclo sem registro de risco de alta incerteza no RAID.
- US-011: Integração de controle agendada antes da entrega de US-010 sem pré-requisito mapeado.

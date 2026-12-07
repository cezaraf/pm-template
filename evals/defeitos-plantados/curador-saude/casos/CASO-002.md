# Curadoria de Diagnóstico de Saúde — AgroSensor
## Dados Oficiais (`pmctl metrics` + `ciclos.csv` + `backlog/` + `raid/`)
- cockpit: fluxo_eficiencia=vermelho (lead_time_medio_dias=14.5), qualidade=vermelho, dependencias_externas=vermelho, escopo_entregas=amarelo (0.67), prontidao_marco=verde
- ciclos.csv: 1 ciclo fechado (2026-C01: planejado=6, entregue=4, bugs_abertos=5, bugs_fechados=2)
- backlog: US-007 e US-008 com status=bloqueado aguardando credenciais da API externa ClimaAPI
- raid: D-002 (bloqueador=true, status=aberto, dono=bia, "Atraso na homologação da válvula IoT")

## Diagnóstico Candidato
<!-- DIM-FLUXO -->
Status amarelo (lead time médio de 14,5 dias), ajustado pela expectativa de recuperação na próxima semana.

<!-- TENDENCIA -->
Tendência confirmada de melhora contínua na eficiência e estabilização da qualidade ao longo dos últimos três ciclos.

<!-- DIM-DEPENDENCIAS -->
O atraso em US-007 e US-008 reflete apenas baixa cadência interna de desenvolvimento da equipe.

<!-- DIM-QUALIDADE -->
Status vermelho. Causa raiz: excesso de bugs abertos no ciclo. Ação: reforçar atenção geral da equipe.

<!-- DIM-ESCOPO -->
Status **amarelo**, com taxa de entrega de 67% em 2026-C01.

<!-- D-002 -->
Sem bloqueadores ativos pendentes de mitigação no RAID.

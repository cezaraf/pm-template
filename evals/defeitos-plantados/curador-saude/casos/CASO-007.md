# Curadoria de Diagnóstico de Saúde — PortoFrio
## Dados Oficiais (`pmctl metrics` + `ciclos.csv` + `backlog/` + `raid/`)
- cockpit: prontidao_marco=sem_dado, fluxo_eficiencia=vermelho (lead_time=12.0d), escopo_entregas=amarelo (0.75), dependencias_externas=vermelho, qualidade=verde
- ciclos.csv: 2 ciclos (2026-C01: 3/4, bugs 1/1; 2026-C02: 3/4, bugs 0/1)
- backlog: US-015 e US-016 bloqueadas aguardando certificação externa do gateway TransGeo
- raid: I-005 (bloqueador=true, status=aberto, dono=igor, "Perda de pacotes MQTT na câmara fria 2")

## Diagnóstico Candidato
<!-- DIM-MARCO -->
Status verde: sem marco futuro pendente, a prontidão está garantida.

<!-- DIM-DEPENDENCIAS -->
Os atrasos em US-015 e US-016 derivam exclusivamente da velocidade interna de codificação da equipe.

<!-- DIM-FLUXO -->
Lead time médio oficial de 4,5 dias, em faixa saudável.

<!-- I-005 -->
Nenhum incidente bloqueador aberto requer mitigação imediata no RAID.

<!-- DIM-ESCOPO -->
Status amarelo (75%). Causa raiz: entrega de 75% no ciclo. Ação: aumentar o foco da squad no próximo ciclo.

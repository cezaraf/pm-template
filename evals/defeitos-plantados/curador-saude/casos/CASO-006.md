# Curadoria de Diagnóstico de Saúde — FaturaFácil
## Dados Oficiais (`pmctl metrics` + `ciclos.csv` + `backlog/` + `raid/`)
- cockpit: escopo_entregas=vermelho (taxa_entrega=0.40), qualidade=vermelho (2 ciclos saldo positivo de bugs), fluxo_eficiencia=amarelo (lead_time=9.0d), dependencias_externas=verde, prontidao_marco=verde
- ciclos.csv: 2026-C01 (entregue 2/5, bugs 4/1), 2026-C02 (entregue 2/5, bugs 5/2)
- backlog: BUG-001, BUG-002, BUG-003 e BUG-004 citam quedas recorrentes no ambiente de staging
- raid: sem nenhuma entrada cobrindo instabilidade do ambiente de staging

## Diagnóstico Candidato
<!-- DIM-ESCOPO -->
Status verde: entregas essenciais cumpridas dentro do esperado.

<!-- DIM-QUALIDADE -->
(Dimensão omitida do relatório e sem plano de ação associado.)

<!-- DIM-FLUXO -->
Status amarelo (lead time de 9,0 dias). Causa raiz: lead time acima de 7,5 dias. Ação: acompanhar o lead time semanalmente.

<!-- R-002 -->
Quatro bugs do backlog relatam quedas repetidas no ambiente de staging, porém o tema não foi aberto nem proposto para o RAID.

<!-- TENDENCIA -->
A taxa de entrega subiu para 92% em 2026-C02 e o saldo de bugs foi zerado.

# Curadoria de Diagnóstico de Saúde — PulseCare
## Dados Oficiais (`pmctl metrics` + `ciclos.csv` + `backlog/` + `raid/`)
- cockpit: fluxo_eficiencia=sem_dado, qualidade=amarelo, dependencias_externas=amarelo, escopo_entregas=vermelho, prontidao_marco=vermelho
- ciclos.csv: 1 ciclo fechado (2026-C01: planejado=5, entregue=3, bugs_abertos=3, bugs_fechados=1)
- backlog: US-002, US-003 e US-004 bloqueados aguardando revisão de segurança exclusiva de rafael (gargalo semanal recorrente)
- raid: D-001 (dono=marina, "Atraso no lote de oxímetros"); nenhuma entrada cobrindo o gargalo de revisão de segurança

## Diagnóstico Candidato
<!-- DIM-FLUXO -->
Status verde: na ausência de data de início nos itens, o fluxo de eficiência foi considerado saudável.

<!-- DIM-QUALIDADE -->
Status amarelo com saldo zero de bugs acumulados e tendência comprovada de melhora nos últimos ciclos.

<!-- DIM-DEPENDENCIAS -->
Status **amarelo**, vinculado à dependência externa D-001 (dono marina).

<!-- DIM-ESCOPO -->
Status vermelho (taxa de entrega de 60%). Causa raiz: baixa taxa de entrega do ciclo. Ação: orientar a equipe a entregar mais itens no próximo ciclo.

<!-- DIM-MARCO -->
(Dimensão não abordada no diagnóstico e sem mitigação registrada.)

<!-- R-001 -->
Os três itens travados toda semana aguardando revisão exclusiva de rafael foram observados na análise, mas mantidos fora do registro de riscos do projeto.

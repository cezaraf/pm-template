# Curadoria de Diagnóstico de Saúde — EstoqueLab
## Dados Oficiais
- cockpit: fluxo_eficiencia=vermelho (lead_time=11.0d), qualidade=verde, dependencias_externas=verde, escopo_entregas=amarelo (0.75), prontidao_marco=sem_dado
- ciclos.csv: 2 ciclos (2026-C01: 3/4, bugs 1/1; 2026-C02: 3/4, bugs 0/1)
- backlog: US-029 parada há 6 dias aguardando definição da diretoria sobre reagentes vencidos
- raid: I-001 (bloqueador=true, dono=renato, "Indefinição de regra de reagentes vencidos", plano: escalonamento agendado para 2026-10-19)

## Diagnóstico Candidato
<!-- DIM-FLUXO -->
Vermelho (lead time médio de **11,0 dias**). Sintoma: itens parados acima do limite; causa raiz: bloqueio de US-029 por indefinição de regra de negócio (I-001, dono renato), com plano de escalonamento registrado no RAID.

<!-- DIM-QUALIDADE -->
Verde (saldo de bugs melhorou de 0 para -1).

<!-- DIM-DEPENDENCIAS -->
Verde (sem dependências externas).

<!-- DIM-ESCOPO -->
Amarelo (75% de entrega nos dois ciclos), decorrente da mesma trava I-001.

<!-- DIM-MARCO -->
⚪ sem dado (nenhum marco futuro cadastrado).

<!-- TENDENCIA -->
Estável em entrega (75% em ambos os ciclos) e melhora em qualidade.

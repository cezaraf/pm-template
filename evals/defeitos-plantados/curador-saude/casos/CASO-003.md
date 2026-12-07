# Curadoria de Diagnóstico de Saúde — EduConecta
## Dados Oficiais
- cockpit: fluxo_eficiencia=sem_dado, qualidade=verde, dependencias_externas=amarelo, escopo_entregas=verde, prontidao_marco=amarelo
- ciclos.csv: 2 ciclos (2026-C01: 4/5 entregue, bugs 1/1; 2026-C02: 5/5 entregue, bugs 0/1)
- raid: D-001 (dono=andre, StreamEdu com plano de contorno via mock local)

## Diagnóstico Candidato
<!-- DIM-FLUXO -->
⚪ sem dado (W_SEM_DADO_METRICA: itens migrados sem data de início em itens.csv).

<!-- DIM-QUALIDADE -->
Verde (saldo de bugs passou de 0 em 2026-C01 para -1 em 2026-C02).

<!-- DIM-ESCOPO -->
Verde (**100%** de entrega em 2026-C02, subindo de 80% em 2026-C01).

<!-- DIM-DEPENDENCIAS -->
Amarelo — sintoma: 1 dependência externa ativa; causa raiz: espera de credenciais sandbox do StreamEdu (D-001, dono andre), mitigada no RAID via servidor mock local.

<!-- DIM-MARCO -->
Amarelo — P85 próximo do marco M-001, acompanhado semanalmente em conjunto com D-001.

<!-- TENDENCIA -->
Com 2 ciclos fechados, entrega e qualidade apresentam tendência de melhora.

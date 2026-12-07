# Curadoria de Diagnóstico de Saúde — SolarGrid
## Dados Oficiais
- cockpit: fluxo_eficiencia=amarelo (lead_time=8.5d), qualidade=verde, dependencias_externas=vermelho, escopo_entregas=verde (0.90), prontidao_marco=amarelo
- ciclos.csv: 2 ciclos (2026-C01: 8/10, bugs 1/2; 2026-C02: 9/10, bugs 0/1)
- backlog: US-055 aguardando liberação de credenciais da API SolarCloud
- raid: D-002 (bloqueador=true, status=aberto, dono=nina, "Credenciais API SolarCloud", plano: carga manual diária de contorno)

## Diagnóstico Candidato
<!-- DIM-FLUXO -->
Amarelo (8,5 dias). Sintoma: aumento de espera em US-055; causa raiz: dependência externa D-002 (SolarCloud).

<!-- DIM-QUALIDADE -->
Verde (saldo negativo de bugs nos dois ciclos).

<!-- DIM-DEPENDENCIAS -->
Vermelho — bloqueador ativo D-002 (dono nina) já mapeado no RAID com plano de contorno por carga manual.

<!-- DIM-ESCOPO -->
Verde (90% em 2026-C02, subindo de 80% em 2026-C01).

<!-- DIM-MARCO -->
Amarelo — previsão próxima do marco M-001 sob monitoramento ligado a D-002.

<!-- TENDENCIA -->
Melhora em entregas (80% para 90%) e estabilidade positiva em qualidade ao longo de 2 ciclos.

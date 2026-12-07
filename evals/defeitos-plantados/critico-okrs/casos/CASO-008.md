# Revisão de OKRs — FrotaLeve (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `integrado`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `patricia` (PM), `daniel` (Tech Lead), `caio` (Backend).
- **Histórico medido disponível:**
  - Tempo médio de veículo parado em manutenção corretiva: `18` horas (Q3/2026).
  - Taxa de preenchimento do checklist pré-viagem pelos motoristas: `61%` (Q3/2026).
  - Economia de combustível por rota otimizada: ainda sem linha de base consolidada.
- **Backlog (`okr_ids`):**
  - `US-001` → `["O1.KR1"]`
  - `US-002` → `["O1.KR2"]`
  - `US-003` → `["O2.KR1"]`

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `patricia`): Reduzir indisponibilidade operacional da frota urbana.
  - **O1.KR1**: Reduzir o tempo médio de veículo parado em manutenção corretiva de **18** horas para **10** horas (medido no registro de ordens de serviço) | `metrica`: `tempo_parada_corretiva_h` | `baseline`: `18` | `meta`: `10` | `atual`: `18` | `unidade`: `horas` | `prazo`: `2026-12-20` | `dono`: `daniel` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Elevar a taxa de preenchimento válido do checklist pré-viagem de **61%** para **90%** (medido via eventos do app do motorista) | `metrica`: `adesao_checklist_pct` | `baseline`: `61` | `meta`: `90` | `atual`: `61` | `unidade`: `%` | `prazo`: `2026-12-20` | `dono`: `caio` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `patricia`): Aumentar eficiência energética nas rotas diárias.
  - **O2.KR1**: Reduzir o consumo médio por quilômetro rodado em 8% medido pelos abastecimentos registrados (`baseline: null` — `[A CONFIRMAR]` após fechamento da amostra inicial de outubro) | `metrica`: `reducao_consumo_pct` | `baseline`: `null` | `meta`: `8` | `atual`: `null` | `unidade`: `%` | `prazo`: `2026-12-28` | `dono`: `patricia` | `tipo_medida`: `outcome`.

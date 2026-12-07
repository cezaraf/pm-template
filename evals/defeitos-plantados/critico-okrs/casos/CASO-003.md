# Revisão de OKRs — AgroSensor (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `integrado`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `tiago` (PM), `renata` (Engenharia), `mateus` (Firmware).
- **Histórico medido disponível:**
  - Latência média de alerta de seca: `45` minutos (Q3/2026).
  - Disponibilidade dos gateways de campo: `92.5%` (Q3/2026).
  - Consumo médio de bateria em modo economia: ainda sem telemetria consolidada.
- **Backlog (`okr_ids`):**
  - `US-001`, `US-002` → `["O1.KR1"]`
  - `US-003` → `["O1.KR2"]`
  - `US-004` → `["O2.KR1"]`

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `tiago`): Garantir confiabilidade dos alertas climáticos em fazendas conectadas.
  - **O1.KR1**: Reduzir a latência média de entrega de alertas críticos de seca de **45** minutos para **10** minutos (medida no log do broker MQTT) | `metrica`: `latencia_alerta_min` | `baseline`: `45` | `meta`: `10` | `atual`: `45` | `unidade`: `min` | `prazo`: `2026-12-15` | `dono`: `renata` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Elevar a disponibilidade mensal dos gateways de campo de **92.5%** para **98.5%** (medida pelo heartbeat diário) | `metrica`: `disponibilidade_gateway_pct` | `baseline`: `92.5` | `meta`: `98.5` | `atual`: `92.5` | `unidade`: `%` | `prazo`: `2026-12-20` | `dono`: `mateus` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `tiago`): Prolongar autonomia energética dos sensores em campo.
  - **O2.KR1**: Atingir autonomia média de 180 dias por carga de bateria medida por telemetria de tensão dos sensores (`baseline: null` — `[A CONFIRMAR]` após coleta das primeiras 2 semanas de piloto) | `metrica`: `autonomia_bateria_dias` | `baseline`: `null` | `meta`: `180` | `atual`: `null` | `unidade`: `dias` | `prazo`: `2026-12-28` | `dono`: `mateus` | `tipo_medida`: `outcome`.

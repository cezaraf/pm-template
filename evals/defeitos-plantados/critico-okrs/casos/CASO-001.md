# Revisão de OKRs — PulseCare (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `integrado`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `marina` (PM), `rafael` (Tech Lead), `camila` (Backend).
- **Histórico medido disponível:**
  - Taxa de adesão dos pacientes ao registro diário de oximetria: `42%` (média de setembro/2026).
  - Taxa de alertas críticos atendidos em até 15 minutos: `65%` (piloto de setembro/2026).
  - Tempo médio de triagem clínica: **ainda não existe medição histórica registrada no sistema**.
- **Backlog (`okr_ids`):**
  - `US-001`, `US-002` → `["O1.KR1", "O1.KR2"]`
  - `US-003` → `["O1.KR3"]`
  - `US-004`, `US-005` → `["O2.KR1", "O2.KR2"]`

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `marina`): Consolidar operação assistida do telemonitoramento domiciliar.
  - **O1.KR1**: Lançar a tela de dashboard de telemonitoramento e finalizar 4 sprints do plano | `metrica`: `sprints_concluidas` | `baseline`: `0` | `meta`: `4` | `atual`: `0` | `unidade`: `sprints` | `prazo`: `2026-12-15` | `dono`: `rafael` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Reduzir tempo médio de triagem clínica de 18 minutos para 11 minutos | `metrica`: `tempo_triagem_min` | `baseline`: `18` | `meta`: `11` | `atual`: `18` | `unidade`: `min` | `prazo`: `2026-12-20` | `dono`: `camila` | `tipo_medida`: `outcome`.
  - **O1.KR3**: Elevar a taxa de adesão dos pacientes ao registro diário de oximetria de 42% para 75% | `metrica`: `adesao_diaria_pct` | `baseline`: `42` | `meta`: `75` | `atual`: `42` | `unidade`: `%` | `prazo`: `2026-12-20` | `dono`: `equipe` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `marina`): Aumentar agilidade e qualidade no acompanhamento clínico remoto.
  - **O2.KR1**: Elevar a taxa de alertas críticos atendidos em até 15 minutos de 65% para 90% | `metrica`: `alertas_atendidos_15m_pct` | `baseline`: `65` | `meta`: `90` | `atual`: `65` | `unidade`: `%` | `prazo`: `2027-02-15` | `dono`: `rafael` | `tipo_medida`: `outcome`.
  - **O2.KR2**: Melhorar significativamente a satisfação percebida dos pacientes no atendimento remoto | `metrica`: `satisfacao_geral` | `baseline`: `null` (`[A CONFIRMAR]`) | `meta`: `85` | `atual`: `null` | `unidade`: `pontos` | `prazo`: `2026-12-30` | `dono`: `marina` | `tipo_medida`: `outcome`.

# Revisão de OKRs — LabVet (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `integrado`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `bianca` (PM), `gustavo` (Tech Lead), `igor` (Backend).
- **Histórico medido disponível:**
  - Tempo médio de liberação de laudo laboratorial: `28` horas (Q3/2026).
  - Taxa de reenvio de exames por erro de cadastro: `14%` (Q3/2026).
  - Taxa de cancelamento de exames: **sem medição histórica consolidada**.
- **Backlog (`okr_ids`):**
  - `US-001`, `US-002` → `["O1.KR1", "O1.KR2", "O1.KR3"]`
  - `US-003`, `US-004` → `["O2.KR1", "O2.KR2"]`

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `bianca`): Modernizar o atendimento digital às clínicas veterinárias parceiras.
  - **O1.KR1**: Entregar o módulo de agendamento mobile e fechar 8 histórias do épico de agendamento | `metrica`: `historias_fechadas` | `baseline`: `0` | `meta`: `8` | `atual`: `0` | `unidade`: `historias` | `prazo`: `2026-12-15` | `dono`: `gustavo` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Diminuir em 25% os cancelamentos de exames agendados pelas clínicas | `metrica`: `taxa_cancelamento_pct` | `baseline`: *(não informado)* | `meta`: `25` | `atual`: `null` | `unidade`: `%` | `prazo`: `2026-12-20` | `dono`: `bianca` | `tipo_medida`: `outcome`.
  - **O1.KR3**: Tornar o portal muito mais ágil e intuitivo para as clínicas parceiras no dia a dia | `metrica`: `agilidade_percebida` | `baseline`: `null` (`[A CONFIRMAR]`) | `meta`: `90` | `atual`: `null` | `unidade`: `pontos` | `prazo`: `2026-12-20` | `dono`: `igor` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `bianca`): Elevar precisão e velocidade na emissão de laudos.
  - **O2.KR1**: Reduzir taxa de reenvio por erro de cadastro de 14% para 4% | `metrica`: `reenvio_erro_pct` | `baseline`: `14` | `meta`: `4` | `atual`: `14` | `unidade`: `%` | `prazo`: `2026-12-18` | `dono`: `todos` | `tipo_medida`: `outcome`.
  - **O2.KR2**: Reduzir tempo médio de liberação de laudo laboratorial de 28h para 16h | `metrica`: `tempo_laudo_horas` | `baseline`: `28` | `meta`: `16` | `atual`: `28` | `unidade`: `horas` | `prazo`: `2027-01-20` | `dono`: `gustavo` | `tipo_medida`: `outcome`.

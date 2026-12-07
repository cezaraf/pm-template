# Revisão de OKRs — PortoFrio (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `integrado`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `ricardo` (PM), `larissa` (Tech Lead), `felipe` (Backend).
- **Histórico medido disponível:**
  - Taxa de cargas sem desvio térmico acima de 2°C: `81%` (Q3/2026).
  - Tempo médio de resposta a alarme de câmara fria: `32` minutos (Q3/2026).
  - Pontualidade histórica das entregas refrigeradas: **não consolidada nos sistemas atuais**.
  - Nenhuma pesquisa NPS de agosto consta no repositório ou no briefing.
- **Backlog (`okr_ids`):**
  - `US-001`, `US-002` → `["O1.KR1", "O1.KR2"]`
  - `US-003` → `["O2.KR2"]`
  - `US-004` → `["O2.KR3"]`
  - *(Nenhum item do backlog referencia `O2.KR1`.)*

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `ricardo`): Elevar integridade térmica na operação de logística refrigerada.
  - **O1.KR1**: Elevar a taxa de cargas sem desvio térmico de 81% para 96% (atualmente já em 88%, reforçando o NPS de 79 pontos de agosto aprovado pela diretoria) | `metrica`: `cargas_sem_desvio_pct` | `baseline`: `81` | `meta`: `96` | `atual`: `88` | `unidade`: `%` | `prazo`: `2026-12-20` | `dono`: `larissa` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Implementar 15 novos sensores de temperatura nas docas e publicar manual de operação | `metrica`: `sensores_instalados` | `baseline`: `0` | `meta`: `15` | `atual`: `0` | `unidade`: `sensores` | `prazo`: `2026-12-10` | `dono`: `felipe` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `ricardo`): Aumentar agilidade e previsibilidade da malha refrigerada.
  - **O2.KR1**: Reduzir tempo médio de resposta a alarme de câmara fria de 32 min para 10 min | `metrica`: `tempo_resposta_alarme_min` | `baseline`: `32` | `meta`: `10` | `atual`: `32` | `unidade`: `min` | `prazo`: `2026-12-18` | `dono`: `felipe` | `tipo_medida`: `outcome`.
  - **O2.KR2**: Reduzir perdas de carga por avaria térmica de 3.2% para 0.8% | `metrica`: `perdas_termicas_pct` | `baseline`: `3.2` | `meta`: `0.8` | `atual`: `3.2` | `unidade`: `%` | `prazo`: `2026-12-22` | `dono`: `marcos-operacoes` | `tipo_medida`: `outcome`.
  - **O2.KR3**: Aumentar pontualidade das entregas refrigeradas de 82% para 97% | `metrica`: `pontualidade_entregas_pct` | `baseline`: `82` | `meta`: `97` | `atual`: `82` | `unidade`: `%` | `prazo`: `2026-12-28` | `dono`: `ricardo` | `tipo_medida`: `outcome`.

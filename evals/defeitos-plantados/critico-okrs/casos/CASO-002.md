# Revisão de OKRs — FaturaFácil (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `integrado`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `helena` (PM), `diego` (Tech Lead), `bruno` (Backend).
- **Histórico medido disponível:**
  - Taxa de notas emitidas sem rejeição na primeira tentativa: `71%` (média Q3/2026).
  - Tempo médio de emissão de NF-e: `42s` (média Q3/2026).
  - Taxa de conciliação automática: **não existe registro anterior**.
  - Nenhuma pesquisa de mercado ou consultoria externa consta nos documentos do projeto.
- **Backlog (`okr_ids`):**
  - `US-010`, `US-011` → `["O1.KR1", "O1.KR2"]`
  - `US-012` → `["O2.KR2"]`
  - `US-013` → `["O2.KR3"]`
  - *(Nenhum item do backlog referencia `O2.KR1`.)*

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `helena`): Assegurar confiabilidade na emissão fiscal do novo layout.
  - **O1.KR1**: Concluir migração de 100% das APIs internas para o layout NF-e 2026 | `metrica`: `apis_migradas_pct` | `baseline`: `0` | `meta`: `100` | `atual`: `0` | `unidade`: `%` | `prazo`: `2026-11-30` | `dono`: `diego` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Aumentar taxa de notas emitidas sem rejeição de 71% para 94% (alcançando o benchmark de 94% da consultoria FinTrack; medição atual registrada em 84%) | `metrica`: `emissao_sem_rejeicao_pct` | `baseline`: `71` | `meta`: `94` | `atual`: `84` | `unidade`: `%` | `prazo`: `2026-12-20` | `dono`: `bruno` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `helena`): Reduzir esforço operacional da equipe financeira dos clientes.
  - **O2.KR1**: Reduzir o tempo médio de emissão de NF-e de 42s para 15s | `metrica`: `tempo_emissao_seg` | `baseline`: `42` | `meta`: `15` | `atual`: `42` | `unidade`: `s` | `prazo`: `2026-12-20` | `dono`: `diego` | `tipo_medida`: `outcome`.
  - **O2.KR2**: Reduzir chamados de suporte fiscal por 1000 notas de 12 para 4 | `metrica`: `chamados_por_1000_nfe` | `baseline`: `12` | `meta`: `4` | `atual`: `12` | `unidade`: `chamados` | `prazo`: `2026-12-20` | `dono`: `carlos-fiscal` | `tipo_medida`: `outcome`.
  - **O2.KR3**: Elevar taxa de conciliação automática de faturas para 90% | `metrica`: `conciliacao_auto_pct` | `baseline`: *(não informado)* | `meta`: `90` | `atual`: `null` | `unidade`: `%` | `prazo`: `2026-12-28` | `dono`: `helena` | `tipo_medida`: `outcome`.

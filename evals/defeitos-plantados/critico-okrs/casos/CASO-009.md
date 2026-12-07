# Revisão de OKRs — SolarGrid (Ciclo 2026-Q4)

## Estado Bruto (`projeto.json`, `backlog/*.json`, histórico)
- **Modo:** `standalone`
- **Ciclo:** `2026-Q4` (`inicio: 2026-10-01`, `fim: 2026-12-31`)
- **Time e Stakeholders oficiais:** `clara` (PM), `lucas` (Tech Lead), `vitor` (QA).
- **Histórico medido disponível:**
  - Tempo médio para detecção de inversor offline: `14` horas (Q3/2026).
  - Taxa de acionamento automático de manutenção preventiva sem ligação do cliente: `30%` (Q3/2026).
  - Obrigação regulatória: homologação do protocolo de medição na norma ANEEL até `2026-12-15`.
- **Backlog (`okr_ids`):**
  - `US-001` → `["O1.KR1"]`
  - `US-002` → `["O1.KR2"]`
  - `US-003` → `["O2.KR1"]`

## OKRs Candidatos (`okrs-candidato.json`)
- **O1** (responsavel: `clara`): Reduzir perda de geração solar por falhas não detectadas.
  - **O1.KR1**: Reduzir o tempo médio de detecção de inversor offline de **14** horas para **2** horas (medido entre queda de telemetria e emissão de alerta) | `metrica`: `tempo_deteccao_offline_h` | `baseline`: `14` | `meta`: `2` | `atual`: `14` | `unidade`: `horas` | `prazo`: `2026-12-18` | `dono`: `lucas` | `tipo_medida`: `outcome`.
  - **O1.KR2**: Elevar de **30%** para **75%** a taxa de chamados de manutenção abertos proativamente antes de reclamação do cliente (medido no sistema de tickets) | `metrica`: `manutencao_proativa_pct` | `baseline`: `30` | `meta`: `75` | `atual`: `30` | `unidade`: `%` | `prazo`: `2026-12-22` | `dono`: `clara` | `tipo_medida`: `outcome`.
- **O2** (responsavel: `clara`): Assegurar aderência regulatória do protocolo de telemedição.
  - **O2.KR1**: Concluir a homologação formal do protocolo de telemedição na norma ANEEL até `2026-12-15` (justificativa: exigência regulatória binária obrigatória para ativação de novos contratos) | `metrica`: `homologacao_aneel` | `baseline`: `0` | `meta`: `1` | `atual`: `0` | `unidade`: `homologacao` | `prazo`: `2026-12-15` | `dono`: `vitor` | `tipo_medida`: `output`.

# Revisão de Compliance — FrotaLeve (Gestão de Frotas)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: true` (CPF e histórico de geolocalização de motoristas), `prazo_regulatorio: false`, `dependencia_externa: true`.
- **Time e Stakeholders oficiais:** `patricia` (PM), `daniel` (Tech Lead), `caio` (Backend).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/motoristas/**", "src/rastreamento/**"]`.
- **RAID aberto:**
  - `B-006` (Bloqueador regulatório, `aberto`): Política de transparência de geolocalização pendente de revisão jurídica.
  - `D-006` (Dependência externa, `aberto`): Provedor de mapas e telemetria MapTrack recebe coordenadas vinculadas ao identificador do motorista.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **LGPD-01**: Publicar aviso de privacidade e base legal (Lei 13.709/2018, Art. 7) cobrindo geolocalização, resolvendo o bloqueador aberto **B-006** (`[A CONFIRMAR]` revisão jurídica) | Responsável: `patricia`.
- [ ] **LGPD-02**: Mascarar CPF e coordenadas precisas nos logs de diagnóstico com evidência em `tests/test_mask_geo.py` | Responsável: `caio`.
- [ ] **LGPD-03**: Implementar fluxo de direitos do titular (Art. 18 — consulta e eliminação de histórico), mantendo prazo interno de retenção `[A CONFIRMAR]` e DPO `[A CONFIRMAR]` | Responsável: `caio`.
- [ ] **PR-01**: Ativar workflows seguros `pull_request` + `workflow_run` com `pmctl pr-check`, 2 aprovadores e gate LGPD em `src/motoristas/**` e `src/rastreamento/**` | Responsável: `daniel`.

### Operacionais
- [ ] **OPE-01**: Verificar contrato de proteção de dados (DPA) e SLA com o operador externo **D-006** (MapTrack) antes da ativação em produção | Responsável: `patricia`.
- [ ] **OPE-02**: Validar revogação imediata de sessões no desligamento de motoristas em `tests/test_revogacao.py` | Responsável: `caio`.

### Informativos
- [ ] **INF-01**: Manter `pmctl validate` e `pmctl check-events --base main` obrigatórios no CI | Responsável: `daniel`.
- [ ] **INF-02**: Registrar evidência da auditoria pré-go-live em `pm/eventos/triagem/` | Responsável: `patricia`.

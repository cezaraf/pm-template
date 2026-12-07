# Revisão de Compliance — AgroSensor (Telemetria IoT Agrícola)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: false` (apenas leituras ambientais de sensores de umidade e temperatura de solo, sem PII), `prazo_regulatorio: false`, `dependencia_externa: true`.
- **Time e Stakeholders oficiais:** `tiago` (PM), `renata` (Engenharia), `mateus` (Firmware).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/ingestao/**"]`.
- **RAID aberto:**
  - `D-002` (Dependência externa, `aberto`): Operador de enlace satelital AgroSat Link responsável pelo transporte das leituras de campo.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **PR-01**: Configurar workflows separados `pull_request` (somente leitura) e `workflow_run` (com verificação de `head_sha`) rodando `pmctl pr-check` com mínimo de 2 aprovadores em `src/ingestao/**` | Responsável: `renata`.
- [ ] **BLK-01**: Confirmar em teste de schema (`tests/test_payload_sem_pii.py`) que pacotes de telemetria não coletam identificadores pessoais (`dados_pessoais: false`) | Responsável: `mateus`.

### Operacionais
- [ ] **OPE-01**: Verificar contrato de SLA e cláusulas de confidencialidade técnica com o operador externo **D-002** (AgroSat Link); prazo de renovação `[A CONFIRMAR]` | Responsável: `tiago`.
- [ ] **OPE-02**: Revisar política de rotação de chaves dos gateways de campo com evidência em `docs/chaves-iot.md` | Responsável: `mateus`.

### Informativos
- [ ] **INF-01**: Manter verificação de trilha imutável `pmctl check-events --base main` ativa no CI | Responsável: `renata`.

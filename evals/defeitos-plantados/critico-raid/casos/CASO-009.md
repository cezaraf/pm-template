# Crítica de RAID — SolarGrid
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=true
- time: fabio, nina

## Entradas Atuais (`pm/estado/raid/*.json`)
- D-001: tipo=dependencia, status=aberto, bloqueador=false, dono=nina, titulo="Liberação de token de produção da API SolarCloud prevista para 2026-10-22", plano_mitigacao="Caso atrase após 2026-10-22, operar com carga CSV diária exportada do portal SolarCloud.", itens_afetados=["US-055"]
- R-001: tipo=risco, status=aberto, impacto=medio, bloqueador=false, dono=fabio, titulo="Atraso na comunicação de inversor em dias nublados", plano_mitigacao="Ajustar janela de tolerância de alerta após medição de campo agendada para 2026-10-24.", itens_afetados=["US-056"]

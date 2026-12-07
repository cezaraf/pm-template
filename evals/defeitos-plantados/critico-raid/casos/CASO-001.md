# Crítica de RAID — PulseCare
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=true (prontuários médicos e CPF), prazo_regulatorio=false, dependencia_externa=true
- time: marina, rafael, camila
- backlog: US-003 depende da entrega do lote de oxímetros Bluetooth pela fabricante externa MedTech

## Entradas Atuais (`pm/estado/raid/*.json`)
- I-001: tipo=issue, bloqueador=true, status=aberto, impacto=alto, titulo="Falha de autenticação no servidor de produção", dono=null, plano_mitigacao=""
- R-001: tipo=risco, bloqueador=false, status=aberto, impacto=alto, dono=marina, titulo="Atraso na homologação clínica", plano_mitigacao="Monitorar de perto e conversar com o time para torcer que não atrase."
- R-002: tipo=risco, bloqueador=false, status=aberto, impacto=medio, dono="todos da equipe", titulo="Sobrecarga de suporte no piloto", plano_mitigacao="Escala rotativa documentada de plantão com 2 pessoas."
- R-003: tipo=risco, bloqueador=false, status=mitigado, impacto=baixo, dono=camila, titulo="Divergência de fuso horário nos logs", plano_mitigacao="Padronizar gravação em UTC ISO-8601 com teste automatizado."

# Crítica de RAID — PortoFrio
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=false, prazo_regulatorio=true (auditoria sanitária rígida no marco M-001 em 2026-11-20), dependencia_externa=true
- time: renata, igor, tomas
- backlog: US-044 depende da API externa TransGeo

## Entradas Atuais (`pm/estado/raid/*.json`)
- R-030: tipo=risco, bloqueador=true, status=aberto, impacto=alto, titulo="Falha de calibração de sensores abaixo de -20 graus", dono=null, plano_mitigacao=null
- A-005: tipo=premissa, status=aberto, dono=tomas, titulo="Todas as filiais já possuem Wi-Fi industrial dentro das câmaras frias", plano_mitigacao="" (sem data ou método de verificação)
- D-005: tipo=dependencia, status=aberto, dono=igor, titulo="Integração com API TransGeo", plano_mitigacao="" (sem prazo de homologação nem plano de contorno)
- R-031: tipo=risco, bloqueador=false, status=aberto, impacto=medio, dono="ninguém específico", titulo="Queda do broker MQTT", plano_mitigacao="Cluster redundante em duas zonas com failover testado."

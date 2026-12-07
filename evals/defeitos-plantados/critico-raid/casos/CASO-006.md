# Crítica de RAID — FaturaFácil
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=true (CPF e contas bancárias de colaboradores), prazo_regulatorio=false, dependencia_externa=true
- time: carla, bruno, helena
- backlog: US-031 integra pagamentos no ERP externo ContabPro

## Entradas Atuais (`pm/estado/raid/*.json`)
- I-003: tipo=issue, bloqueador=true, status=aberto, impacto=alto, titulo="Erro de arredondamento nos lotes de reembolso", dono=null, plano_mitigacao=""
- R-020: tipo=risco, bloqueador=false, status=aberto, impacto=alto, dono=bruno, titulo="Instabilidade do OCR em notas amassadas", plano_mitigacao="Acompanhar de perto na próxima sprint e ver como fica."
- R-021: tipo=risco, bloqueador=false, status=aberto, impacto=medio, dono="equipe", titulo="Falha intermitente no envio de e-mail de aprovação", plano_mitigacao="Fila de retentativa com DLQ e alerta automático após 3 falhas."

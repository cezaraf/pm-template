# Crítica de RAID — AgroSensor
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=true
- time: lucas, bia, diego
- backlog: US-010, US-011, US-012 e US-013 (todos os itens críticos da trilha principal) estão atribuídos exclusivamente a diego (ponto único de falha)

## Entradas Atuais (`pm/estado/raid/*.json`)
- R-010: tipo=risco, bloqueador=true, status=escalado, impacto=alto, dono=diego, titulo="Perda de conectividade 4G nas estufas", plano_mitigacao=null
- A-001: tipo=premissa, status=aberto, dono=lucas, titulo="Sensores antigos suportam firmware v3 sem troca de placa", plano_mitigacao="" (nenhuma data ou método de validação definidos)
- D-001: tipo=dependencia, status=aberto, dono=bia, titulo="API externa ClimaAPI", plano_mitigacao="" (sem prazo esperado nem contorno caso falhe)
- R-011: tipo=risco, bloqueador=false, status=aberto, impacto=medio, dono="a definir depois", titulo="Queda de energia na estufa", plano_mitigacao="Acionamento automático do gerador auxiliar testado mensalmente."

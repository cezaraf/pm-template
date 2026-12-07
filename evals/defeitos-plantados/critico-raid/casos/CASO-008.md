# Crítica de RAID — LabVet
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=false
- time: elisa, mateus

## Entradas Atuais (`pm/estado/raid/*.json`)
- R-002: tipo=risco, status=aberto, impacto=medio, bloqueador=false, dono=mateus, titulo="Planilhas CSV legadas em Latin-1 corrompendo acentos", plano_mitigacao="Rodar script de validação UTF-8/Latin-1 sobre amostra real até 2026-10-20 e rejeitar linhas inválidas com relatório.", itens_afetados=["US-050"]
- A-002: tipo=premissa, status=aberto, dono=elisa, titulo="Catálogo de exames atualizado pela coordenação até 2026-10-19", plano_mitigacao="Revisão agendada com a veterinária chefe em 2026-10-19."

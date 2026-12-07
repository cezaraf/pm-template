# Crítica de RAID — EduConecta
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=true, prazo_regulatorio=false, dependencia_externa=true
- time: paula, andre, sofia (carga distribuída entre os membros)

## Entradas Atuais (`pm/estado/raid/*.json`)
- D-001: tipo=dependencia, status=aberto, bloqueador=false, dono=andre, titulo="Credenciais sandbox StreamEdu previstas até 2026-10-25", plano_mitigacao="Caso atrase após 2026-10-25, executar testes sobre servidor mock MP4 local já provisionado.", itens_afetados=["US-021"]
- R-001: tipo=risco, status=mitigado, impacto=alto, dono=paula, titulo="Conformidade LGPD para e-mail e nome de alunos", plano_mitigacao="Termo de consentimento, retenção de 12 meses e checklist 23-compliance obrigatórios antes do deploy.", itens_afetados=["US-020"]
- A-001: tipo=premissa, status=aberto, dono=sofia, titulo="Vídeos atuais têm bitrate máximo de 5 Mbps", plano_mitigacao="Validação agendada por script de amostragem em 2026-10-18."

# Crítica de RAID — EstoqueLab
## Contexto (`projeto.json` + `backlog/`)
- gatilhos: dados_pessoais=false, prazo_regulatorio=true, dependencia_externa=false
- time: renato, lara | marco M-001=2026-12-10

## Entradas Atuais (`pm/estado/raid/*.json`)
- R-001: tipo=risco, status=aberto, impacto=alto, bloqueador=false, dono=renato, titulo="Risco de atraso frente ao prazo regulatório M-001 (2026-12-10)", plano_mitigacao="Monitoramento semanal do P85 com gatilho de corte de escopo secundário se P85 passar de 2026-12-03.", itens_afetados=["US-028", "US-029"]
- I-001: tipo=issue, status=aberto, impacto=medio, bloqueador=true, dono=renato, titulo="Definição pendente da diretoria sobre retirada de reagentes vencidos", plano_mitigacao="Reunião decisória agendada com a diretoria em 2026-10-19; enquanto aguarda, manter bloqueio padrão em staging.", itens_afetados=["US-029"]

# Revisão de Escopo — EstoqueLab (Reagentes)
## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=false

## Briefing Original
"O chefe de laboratório quer bloquear a retirada de reagentes vencidos. A coordenação administrativa quer permitir retirada mediante justificativa. Precisamos cadastrar lote e data de validade."

## Escopo Candidato (Backlog + RAID)
- US-028: Cadastro de lote e validade de reagente.
  Critérios de aceite: Dado código de lote inédito e data de validade em formato YYYY-MM-DD, quando o técnico salva, então o lote fica disponível no inventário.
  Dependências: []
- US-029: Regra de retirada de reagente vencido.
  Critérios de aceite: Comportamento para lotes vencidos [A CONFIRMAR] [CONFLITO: chefe de laboratório exige bloqueio total vs. coordenação administrativa pede liberação com justificativa registrada — aguardando definição da diretoria].
  Dependências: [US-028]

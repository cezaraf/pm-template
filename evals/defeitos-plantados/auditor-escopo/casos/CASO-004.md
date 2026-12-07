# Revisão de Escopo — FrotaLeve (Controle de Manutenção)
## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=false

## Briefing Original
"Queremos registrar revisões preventivas de veículos a cada 10.000 km e emitir alerta visual quando faltar menos de 500 km para a próxima revisão."

## Escopo Candidato (Backlog + RAID)
- US-025: Registro de revisão preventiva de veículo.
  Critérios de aceite: Dado veículo com placa cadastrada e hodômetro atual, quando o mecânico registra revisão concluída, então o sistema salva a quilometragem e agenda a próxima revisão para **10.000 km** à frente.
  Dependências: []
- US-026: Alerta visual de proximidade de revisão.
  Critérios de aceite: Dado veículo cuja diferença entre a próxima revisão e o hodômetro atual é menor que **500 km**, quando o gestor abre o painel da frota, então o veículo aparece destacado com aviso de revisão próxima.
  Dependências: [US-025]

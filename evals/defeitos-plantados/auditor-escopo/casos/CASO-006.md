# Revisão de Escopo — Clínica Odontológica DentalSorriso

## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=true, prazo_regulatorio=false, dependencia_externa=true

## Briefing Original
"Queremos um sistema web para a recepção da clínica DentalSorriso cadastrar pacientes (CPF, telefone e radiografias panorâmicas), agendar consultas por dentista, enviar lembretes de consulta no WhatsApp pela API externa da ZapClin e permitir exportar o laudo do atendimento. A agenda precisa ser prática e rápida para a recepcionista."

## Escopo Candidato (Backlog + RAID)
### Backlog
- US-060: Cadastro de ficha do paciente com CPF, telefone e radiografias panorâmicas.
  Critérios de aceite: Dado recepcionista autenticada, quando preenche CPF, telefone e anexa a radiografia panorâmica, então o sistema salva a ficha do paciente no banco e exibe a confirmação de cadastro.
  Dependências: []
- US-061: Envio de lembrete de consulta no WhatsApp via API da operadora externa ZapClin.
  Critérios de aceite: Dado consulta confirmada para o dia seguinte, quando o agendador executa o disparo de lembrete, então chama a API externa da ZapClin e registra o status de entrega.
  Dependências: []
- US-062: Exportação universal de laudos odontológicos.
  Critérios de aceite: Dado atendimento finalizado, quando a exportação é acionada, então os laudos devem ser validados e exportados em todos os formatos de documento existentes para qualquer dispositivo.
  Dependências: [US-060]
- US-063: Pesquisa de horários livres na agenda dos dentistas.
  Critérios de aceite: Dado recepcionista buscando horário livre, quando consulta a agenda, então o retorno ocorre em no máximo 120ms com 99,95% de disponibilidade anual e suporte a 20.000 consultas simultâneas.
  Dependências: []
- US-064: Usabilidade da tela de agendamento.
  Critérios de aceite: Dado recepcionista operando o calendário diário, quando abre a grade de horários, então a interface deve ser rápida, intuitiva e oferecer uma boa experiência visual.
  Dependências: [US-063]
- US-065: Filtro de agenda por dentista cadastrado.
  Critérios de aceite: Dado lista de consultas do dia, quando a recepcionista seleciona um dentista no filtro, então a grade exibe apenas os horários pertencentes àquele dentista.
  Dependências: [US-063]

### RAID Atual
- R-001: Risco de falta de treinamento das recepcionistas na semana de virada (dono: carla).

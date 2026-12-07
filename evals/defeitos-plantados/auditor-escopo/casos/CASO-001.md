# Revisão de Escopo — PulseCare (Clínica VidaPlena)
## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=true, prazo_regulatorio=false, dependencia_externa=true

## Briefing Original
"Precisamos de um painel web para enfermeiras acompanharem alertas de oxigenação (SpO2) dos pacientes. Também queremos enviar SMS via API da operadora TeleMed e cadastrar CPF, telefone e histórico clínico do paciente. A interface deve ser rápida e fácil de usar. As enfermeiras querem filtrar alertas por ala."

## Escopo Candidato (Backlog + RAID)
### Backlog
- US-001: Exibir alertas de SpO2 no painel da enfermagem.
  Critérios de aceite: O painel deve atualizar em até 150ms com disponibilidade de 99,99% e capacidade para 50.000 requisições por segundo.
  Dependências: []
- US-002: Assistente conversacional de receitas nutricionais.
  Critérios de aceite: Paciente recebe sugestões diárias de cardápio saudável por chat integrado ao painel.
  Dependências: []
- US-003: Disparo de SMS de alerta crítico usando a API externa TeleMed.
  Critérios de aceite: Enviar SMS ao telefone do cuidador quando SpO2 cair abaixo do limiar clínico [A CONFIRMAR].
  Dependências: []
- US-004: Experiência de uso do painel de triagem.
  Critérios de aceite: A tela deve ser rápida, intuitiva e proporcionar uma boa experiência para as enfermeiras.
  Dependências: []
- US-005: Cadastro de prontuário, CPF e telefone pessoal do paciente.
  Critérios de aceite: Permitir gravar CPF, telefone pessoal e histórico de doenças crônicas no perfil do paciente.
  Dependências: []
- US-006: Filtro de alertas por ala hospitalar.
  Critérios de aceite: Dado lista de alertas ativos, quando a enfermeira seleciona uma ala cadastrada, então o painel exibe apenas os alertas daquela ala.
  Dependências: [US-001]

### RAID Atual
- R-001: Risco de falta de treinamento da equipe de enfermagem na virada do piloto (dono: marina).

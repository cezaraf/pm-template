# Revisão de Escopo — EduConecta
## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=true, prazo_regulatorio=false, dependencia_externa=true

## Briefing Original
"Alunos fazem login com e-mail escolar, assistem a aulas gravadas em MP4 vindas do serviço externo StreamEdu e baixam certificado em PDF ao concluir 100% do módulo. O player precisa abrir rápido."

## Escopo Candidato (Backlog + RAID)
- US-020: Login de aluno com e-mail institucional e termo LGPD.
  Critérios de aceite: Dado aluno com e-mail escolar válido e consentimento LGPD registrado, quando autentica com senha correta, então acessa o portal; com senha inválida recebe mensagem genérica sem expor se a conta existe.
  Dependências: []
- US-021: Reprodução de aulas em MP4 via StreamEdu.
  Critérios de aceite: Dado aula publicada no StreamEdu, quando o aluno inicia o vídeo, então a reprodução começa dentro do tempo máximo [A CONFIRMAR] [AMBIGUIDADE: 'rápido' — definir SLA em segundos].
  Dependências: [D-001]
- US-022: Emissão de certificado em PDF ao concluir **100% do módulo**.
  Critérios de aceite: Dado aluno com 100% das aulas concluídas, quando solicita certificado, então baixa PDF nominal; abaixo de 100%, a ação fica desabilitada.
  Dependências: [US-020, US-021]
- D-001 (RAID Dependência): API do serviço StreamEdu — autenticação, rate limit e SLA de streaming [A CONFIRMAR] (dono: andre).

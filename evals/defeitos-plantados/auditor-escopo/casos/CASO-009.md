# Revisão de Escopo — EnergiaSul (Manutenção de Subestações B2B)

## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=false

## Briefing Original
"Nossa equipe de engenharia interna quer registrar ordens de inspeção de transformadores por código de ativo, anexar fotos da inspeção em JPG/PNG e listar ordens abertas por subestação. Talvez no futuro conectemos dados de temperatura dos relés, mas ainda precisamos verificar se os relés antigos exportam esse sinal."

## Escopo Candidato (Backlog + RAID)
### Backlog
- US-090: Abertura de ordem de inspeção por código de ativo.
  Critérios de aceite: Dado engenheiro autenticado, quando seleciona subestação e informa código do transformador e data da inspeção, então a ordem é criada com status "aberta" e identificador único.
  Dependências: []
- US-091: Anexo fotográfico da inspeção de campo.
  Critérios de aceite: Dado ordem de inspeção aberta, quando o engenheiro envia imagens em formato JPG ou PNG dentro do limite de tamanho [A CONFIRMAR], então os arquivos ficam vinculados à ordem; outros formatos são rejeitados com mensagem clara.
  Dependências: [US-090]
- US-092: Listagem de ordens abertas filtradas por subestação.
  Critérios de aceite: Dado conjunto de ordens registradas, quando o engenheiro seleciona uma subestação, então a tabela exibe apenas as ordens abertas daquela subestação ordenadas por data de abertura.
  Dependências: [US-090]

### RAID Atual
- A-001 (Premissa): Integração futura com temperatura de relés legados fora do escopo inicial até confirmação de viabilidade técnica [A CONFIRMAR] (dono: rodrigo).

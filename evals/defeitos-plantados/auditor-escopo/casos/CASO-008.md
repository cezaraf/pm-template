# Revisão de Escopo — BioHorta (Cooperativa Orgânica)

## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=true, prazo_regulatorio=false, dependencia_externa=true

## Briefing Original
"Cooperados precisam cadastrar cestas semanais, receber pedidos de assinantes (nome, endereço e telefone) e gerar etiquetas de entrega pela API externa da transportadora EcoFrete. O Financeiro quer cobrança antecipada na assinatura, mas o Comercial prefere cobrança só após entrega. O carregamento do catálogo precisa ser rápido."

## Escopo Candidato (Backlog + RAID)
### Backlog
- US-080: Cadastro de assinante com dados de entrega e conformidade LGPD.
  Critérios de aceite: Dado novo assinante informando nome, endereço e telefone, quando aceita o termo de privacidade (base legal execução de contrato — Lei 13.709/2018, Art. 7, V) e conclui o cadastro, então os dados são salvos com mascaramento de telefone em logs e opção de exclusão prevista (Art. 18).
  Dependências: []
- US-081: Exibição do catálogo de cestas semanais.
  Critérios de aceite: Dado catálogo ativo da semana, quando o assinante abre a loja, então as cestas disponíveis são listadas dentro do tempo limite [A CONFIRMAR] [AMBIGUIDADE: 'rápido' — definir tempo máximo de carregamento em segundos].
  Dependências: []
- US-082: Momento de cobrança da assinatura semanal.
  Critérios de aceite: Dado pedido confirmado, quando o fluxo de pagamento é definido, então segue a regra aprovada após resolução do [CONFLITO: Financeiro solicita cobrança antecipada na assinatura vs. Comercial solicita cobrança após entrega — decisão pendente de sponsor].
  Dependências: [US-080]
- US-083: Emissão de etiquetas de envio via API externa EcoFrete.
  Critérios de aceite: Dado pedido confirmado com endereço válido, quando o operador gera etiquetas do lote, então o sistema consulta a API da EcoFrete e retorna o PDF de etiqueta.
  Dependências: [US-080, D-001]

### RAID Atual
- D-001 (Dependência externa): API da transportadora EcoFrete — credenciais, SLA e formato de etiqueta [A CONFIRMAR] (dono: fernanda).

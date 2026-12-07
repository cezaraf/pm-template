# Revisão de Escopo — AgroSensor
## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=false

## Briefing Original
- Diretor Agrícola: "A irrigação deve abrir automaticamente sem confirmação humana quando a umidade cair."
- Engenheira de Segurança: "Por risco de alagamento, toda abertura de válvula exige aprovação manual do operador."
- Pedido geral: "Precisamos registrar temperatura das estufas, exportar relatórios para análise e estimar previsão de colheita."

## Escopo Candidato (Backlog + RAID)
- US-010: Acionamento automático das válvulas de irrigação.
  Critérios de aceite: Quando a umidade cair abaixo do limiar [A CONFIRMAR], o sistema abre a válvula imediatamente sem pedir confirmação manual.
- US-011: Exportação de relatórios de temperatura.
  Critérios de aceite: Os dados devem ser validados e exportados em todos os tipos de arquivo existentes para visualização em qualquer dispositivo.
- US-012: Modelo preditivo de colheita.
  Critérios de aceite: Treinar o algoritmo consumindo diretamente a base histórica de 5 anos de sensores de solo do data lake corporativo da fazenda.
- US-013: Coleta periódica de temperatura das estufas.
  Critérios de aceite: Gravar leitura a cada exatos 3,5 segundos com precisão de 0,01 grau Celsius e retenção obrigatória de 10 anos.
- US-014: Marketplace interno de compra e venda de sementes.
  Critérios de aceite: Produtores cadastram ofertas de sementes, adicionam ao carrinho e acumulam pontos de fidelidade.
- US-015: Listagem de estufas cadastradas.
  Critérios de aceite: **Dado conjunto de estufas cadastradas**, quando o operador abre o painel, então o sistema lista nome e identificador de cada estufa.

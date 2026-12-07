# Revisão de Escopo — LogiGrão (Gestão de Armazéns de Grãos)

## Configuração do Projeto (`projeto.json`)
- modo: standalone | gatilhos: dados_pessoais=false, prazo_regulatorio=false, dependencia_externa=true

## Briefing Original
"Precisamos controlar a entrada e saída de caminhões de soja no armazém LogiGrão: registrar placa e tara, ler o peso bruto direto da balança rodoviária do fornecedor BalançaMax e emitir relatório de pesagem. Conflito levantado na reunião: o Gerente Comercial exige bloquear a saída do caminhão sem nota fiscal emitida, enquanto o Supervisor de Pátio exige liberar a saída mesmo antes da nota fiscal para evitar fila na rodovia. O relatório de pesagem precisa lidar bem com picos de safra e tratar divergências."

## Escopo Candidato (Backlog + RAID)
### Backlog
- US-070: Regra de liberação de saída de caminhões na portaria.
  Critérios de aceite: Dado caminhão pesado na saída, quando o operador tenta registrar a liberação sem número de nota fiscal emitida, então o sistema bloqueia definitivamente a saída até a emissão da nota fiscal.
  Dependências: []
- US-071: Previsão automática de deterioração de grãos com dados históricos dos silos.
  Critérios de aceite: Dado fluxo contínuo dos sensores de umidade IoT já instalados nos silos e o histórico climático de 3 anos armazenado na nuvem, quando a umidade ultrapassa o limite, então o sistema gera alerta preditivo de secagem.
  Dependências: []
- US-072: Marketplace integrado de compra e venda de fertilizantes entre fazendas parceiras.
  Critérios de aceite: Dado produtor cadastrado na plataforma, quando publica oferta de fertilizante com preço por tonelada, então outros produtores podem fechar pedidos e acompanhar entregas pelo carrinho integrado.
  Dependências: []
- US-073: Relatório consolidado de pesagens da safra.
  Critérios de aceite: Dado volume de entradas da safra, quando o supervisor gera o relatório, então o sistema opera com alta escala e trata divergências de peso adequadamente.
  Dependências: [US-074]
- US-074: Leitura automática do peso bruto via gateway da balança rodoviária BalançaMax.
  Critérios de aceite: Dado caminhão posicionado sobre a plataforma, quando o operador solicita a pesagem, então o sistema consulta o gateway do fornecedor BalançaMax e preenche o peso bruto em quilogramas.
  Dependências: []
- US-075: Registro de placa e tara na entrada do armazém.
  Critérios de aceite: Dado caminhão chegando na portaria, quando o operador informa placa no padrão Mercosul e tara em kg, então o ticket de entrada é aberto com data e hora de registro.
  Dependências: []

### RAID Atual
- R-001: Queda de energia elétrica no pátio durante pico de colheita (dono: marcelo).

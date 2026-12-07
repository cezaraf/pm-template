# Guia para Leigos — Gestão de Projetos as Code (`pm-template`)

> Este guia foi escrito para **Product Managers, Project Managers, Product Owners, gestores e executivos** — você **não precisa ser programador** para entender e operar a metodologia.

---

## 1. O que é "Gestão de Projetos as Code" (PM-as-Code)?

Em vez de espalhar o projeto em dezenas de planilhas, slides de status, mensagens perdidas e cards sem histórico, o **`pm-template`** guarda toda a gestão do projeto em uma pasta organizada (`pm/`) versionada no Git — com **a IA operando como assistente disciplinada** e **um motor matemático local (`pmctl`) fazendo todas as contas**.

A ideia central cabe em uma linha:

> **A IA escreve, organiza e questiona; o programa `pmctl` calcula e valida; o humano decide.**

---

## 2. Por que isso protege você de "alucinações" da IA?

Quem já tentou pedir a uma IA *"faça o status report"* ou *"calcule o prazo do projeto"* conhece os riscos: a IA pode inventar percentuais, suavizar um risco vermelho para parecer tudo bem, ou misturar uma ideia vaga de reunião com uma decisão aprovada.

O `pm-template` resolve isso com **quatro travas de segurança**:

1. **A IA nunca faz conta de cabeça:** priorização (RICE e WSJF), estimativa PERT, capacidade do time, previsão probabilística (Monte Carlo com 10.000 cenários) e semáforos de saúde (verde/amarelo/vermelho/⚪ sem dado) são calculados pelo motor local **`pmctl`** (Python nativo, 100% offline).
2. **Números ancorados em relatórios:** nos status reports, a IA escreve marcadores (`{{f.p85_semanas}}`, `{{marco.M-001.data_alvo}}`) e o `pmctl` preenche os valores oficiais. Se algum dígito ou data "solto" aparecer inventado, o `pmctl render-report` bloqueia na hora — e para quantidades escritas por extenso (*"noventa por cento"*), o agente isolado `cz-pm-curador` audita o texto contra os dados oficiais.
3. **Histórico imutável:** atas, decisões confirmadas (`DEC-NNNN`), baselines e comunicados ficam em `pm/eventos/` com política *append-only* (uma correção sempre cria um novo evento apontando para o anterior). A proteção local é feita pelo hook de `pre-commit` (`pmctl check-events --staged`) e, em repositórios com CI, reforçada no pull request via `pmctl check-events --base` (o que impede contornos locais com `--no-verify`).
4. **Três revisores independentes (agentes isolados):** antes de finalizar documentos importantes, um revisor sem o viés da conversa principal examina o rascunho:
   - **`cz-pm-auditor` (Auditor):** checa se algo foi inventado (números, prazos, donos, escopo extra) ou se alguma obrigação legal (LGPD) ficou de fora.
   - **`cz-pm-curador` (Curador):** checa se o status report está honesto (sem maquiar risco vermelho), sem jargão técnico para executivos e separando sintoma de causa raiz.
   - **`cz-pm-critico` (Crítico):** faz o papel de "advogado do diabo" (pre-mortem) no plano, no RAID e nos OKRs para encontrar fragilidades antes que virem atrasos reais.

---

## 3. Como a pasta `pm/` se organiza (mapa simples)

| Pasta | O que fica lá (em português claro) |
| --- | --- |
| `pm/estado/` | A foto **atual** do projeto: perfil (`projeto.json`), OKRs (`okrs.json`), backlog (`backlog/US-001.json`...) e riscos/dependências (`raid/R-001.json`...). |
| `pm/regras.json` | Os "limites do painel" calibráveis do seu time (o que é verde/amarelo/vermelho, capacidade útil, termos proibidos em texto executivo). |
| `pm/metricas/` | Histórico automático de quando cada item mudou de fase (`itens.csv`) e de cada ciclo fechado (`ciclos.csv`). |
| `pm/eventos/` | Arquivo **permanente e imutável** de atas, decisões confirmadas (`DEC-NNNN`), baselines de prazo e comunicados enviados. |
| `pm/especificacoes/` | *(Apenas no modo `standalone`)* Cenários de aceite detalhados (`.feature`) versionados junto ao backlog. |
| `pm/publicado/` | O resumo padronizado (`snapshot.json`) que permite acompanhar vários projetos juntos num portfólio sem copiar planilhas. |
| `pm/visoes/` | Telas e relatórios gerados automaticamente em Markdown para leitura humana (podem ser regenerados a qualquer hora). |

---

## 4. Os 3 modos de uso

Você escolhe o modo uma única vez no `/cz-pm-setup`:

- **`standalone`:** para PMs/PMOs gerenciando um projeto em repositório dedicado (sem código ou sem `sdd-template`).
- **`integrado`:** para times que já usam `sdd-template` no repositório do produto; o `pm/` lê o progresso técnico de `sdd/` sem interferir nele.
- **`portfolio`:** para gestores acompanhando vários projetos ao mesmo tempo, agregando automaticamente o `pm/publicado/snapshot.json` de cada um (com alerta automático ⚪ se algum projeto ficou sem atualizar!).

---

## 5. Guia rápido de comandos (o que digitar e quando)

Não precisa decorar tudo — na dúvida, digite apenas **`/cz-pm`** e o roteador lê o projeto e diz exatamente o próximo passo seguro!

| Quando usar | Comando | O que ele faz na prática |
| --- | --- | --- |
| "Por onde eu começo agora?" | `/cz-pm` | Consulta o estado real e recomenda a próxima etapa. |
| Projeto novo (ou atualizar versão) | `/cz-pm-setup` | Cria toda a estrutura `pm/`, regras e proteção de histórico. |
| Definir metas do trimestre | `/cz-pm-okrs` | Estrutura Objetivos e Resultados-Chave mensuráveis (focados em resultado, não lista de tarefas). |
| Transformar briefing em backlog | `/cz-pm-escopo` | Quebra épicos em histórias claras, aponta ambiguidades `[A CONFIRMAR]` e levanta riscos iniciais. |
| Decidir o que fazer primeiro | `/cz-pm-priorizar` | Calcula RICE e WSJF pelo motor e mostra onde valor de negócio e urgência divergem. |
| Montar plano e prever datas reais | `/cz-pm-planejar` | Checa sobrecarga do time, caminho crítico e entrega datas probabilísticas (P50 / P85 / P95). |
| Acabou uma reunião importante | `/cz-pm-ata` | Gera ata imutável separando decisões confirmadas de ideias ainda `[A CONFIRMAR]`. |
| Preciso enviar status report | `/cz-pm-status` | Gera versões para Executivo (curta e sem jargão), Gestor e Time com números ancorados. |
| Algo está atrasando / sinal vermelho | `/cz-pm-saude` | Mostra o painel de 5 dimensões, tendência e separa sintoma da causa raiz. |
| Fim de sprint ou semana | `/cz-pm-fechar-ciclo` | Fecha o ciclo, atualiza métricas históricas e publica o `snapshot.json`. |
| Chegou um pedido solto no chat/email | `/cz-pm-capturar` | Classifica a mensagem (risco, bug, escopo, decisão) com transparência antes de gravar. |
| Projeto trata dados pessoais / LGPD | `/cz-pm-compliance` | Checa requisitos regulatórios e governança de PR (Danger.js). |
| Acompanhar vários projetos juntos | `/cz-pm-portfolio` | Consolida o painel multi-projeto, detecta snapshots velhos e pessoas sobrecarregadas em 2+ projetos (SPOF). |

---

## 6. Exemplo prático (cenário PulseCare)

Imagine a clínica **VidaPlena** lançando o sistema de telemonitoramento domiciliar **PulseCare** com prazo regulatório em `2026-11-30` e dados sensíveis de pacientes (LGPD):

1. No `/cz-pm-setup`, a gestora marca `dados_pessoais: true`, `prazo_regulatorio: true` e `dependencia_externa: true` (lote de oxímetros Bluetooth de fornecedor).
2. No `/cz-pm-escopo`, o briefing diz *"o alerta precisa ser rápido"*. Em vez de inventar "200 ms", a metodologia marca `[AMBIGUIDADE]` e pergunta qual o SLA clínico exigido.
3. No `/cz-pm-priorizar`, o motor calcula RICE e WSJF: a história de histórico de sinais vitais (`US-002`) lidera o ranking combinado, enquanto a história de exportação gerencial (`US-004`) aparece com aviso `W_INPUT_PROPOSTO` até confirmação humana.
4. No `/cz-pm-planejar`, o Monte Carlo mostra a data P85 de entrega comparada ao marco `M-001` e alerta se alguém do time passar da capacidade real.
5. No `/cz-pm-status`, o relatório executivo sai com ~100 palavras, zero jargão técnico, números puxados direto do `pmctl` e o alerta vermelho do fornecedor de oxímetros visível no primeiro parágrafo.

---

## 7. Dicas de ouro para o dia a dia

- **Nunca peça para a IA editar arquivos JSON à mão** em `pm/estado/` — deixe sempre o `pmctl apply` fazer o dry-run (simulação) primeiro e só confirme com `--commit` após revisar o resumo.
- **Confirme antes de publicar:** nenhuma decisão (`DEC-NNNN`), plano ou status report vai para `pm/eventos/` sem o seu "ok" explícito.
- **Sinal `⚪ sem dado` é sinal de honestidade:** significa que falta o dado primário para calcular uma métrica (por exemplo, data de início em `itens.csv` para Cycle Time). Separadamente, quando há menos ciclos fechados que o mínimo em `regras.cockpit.tendencia_min_ciclos`, o diagnóstico declara **tendência insuficiente** em vez de extrapolar.

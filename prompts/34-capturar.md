# Etapa 34 — Captura em Linguagem Natural e Roteamento com Confiança (`/cz-pm-capturar`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Receber entradas livres em linguagem natural (mensagem de chat, e-mail, nota de voz transcrita ou pedido ad-hoc), classificar a intenção em uma entidade canônica do projeto, calcular o nível de confiança via `pmctl calc confidence` com total transparência e preparar uma mutação controlada **sempre sujeita à confirmação humana** antes de qualquer `--commit`.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade do estado:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill capturar --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Nota: `capturar` é permitida nos três modos (`integrado`, `standalone`, `portfolio`); em `portfolio`, restringe-se a registros compatíveis com o portfólio (decisões, acompanhamentos, riscos transversais ou encaminhamento para o projeto dono).
2. Leia `pm/estado/projeto.json`, os IDs existentes em `pm/estado/backlog/` e `pm/estado/raid/` (para evitar duplicatas e continuar a numeração sequencial).

---

## Procedimento

### 1. Extração estruturada (anti-alucinação)

Analise o texto livre fornecido pelo usuário e identifique:
- **Tipo de destino candidato:**
  - `backlog` (`US-NNN`, `TASK-NNN`, `BUG-NNN`) — nova demanda ou defeito acionável.
  - `raid` (`R-NNN`, `A-NNN`, `I-NNN`, `D-NNN`) — risco, premissa, issue/bloqueador ou dependência externa.
  - `decisao` — somente se houver confirmação explícita dos responsáveis; caso contrário, classifique como proposta `[A CONFIRMAR]`.
  - `acompanhamento` (`[ACOMPANHAMENTO]`) — comentário informativo sem ação concreta (não gera card de backlog).
- **Lacunas e ambiguidades:** nunca invente responsável, prazo, estimativa ou severidade ausentes no texto; preencha lacunas com `[A CONFIRMAR]` e sinalize termos vagos com `[AMBIGUIDADE]`.

### 2. Avaliação explícita dos 4 critérios booleanos (`pmctl calc confidence`)

Avalie honestamente cada um dos 4 critérios booleanos exigidos pelo motor:
1. `entidade_conhecida` (`true`/`false`): o texto mapeia sem ambiguidade para exatamente um destino (`backlog`, `raid`, `decisao` ou `acompanhamento`).
2. `campos_obrigatorios_completos` (`true`/`false`): todos os campos mínimos obrigatórios do destino (título claro, tipo, contexto/critério ou impacto) estão presentes na entrada original sem precisar supor.
3. `acao_unica` (`true`/`false`): a entrada descreve uma única ação/item coeso (não mistura múltiplos pedidos distintos numa mesma frase).
4. `sem_referencia_ambigua` (`true`/`false`): não há pronomes/referências soltas (*"aquilo lá"*, *"aquele bug"*, *"falar com o pessoal"*) sem identificação objetiva.

Grave os 4 booleanos em `pm/.staging/captura-confianca.json` e execute:
```bash
python3 pm/scripts/pmctl.py calc confidence --input pm/.staging/captura-confianca.json --json
```

**Nota obrigatória de transparência (`_comum.md §6`):** informe sempre ao usuário que `pmctl calc confidence` agrega deterministicamente os 4 critérios booleanos, mas que a extração desses booleanos foi feita pelo LLM — portanto, **toda mutação continua exigindo confirmação humana explícita**.

### 3. Roteamento conforme `data.confidence` devolvido pelo `pmctl`

- **`high` (4/4 critérios `true`):**
  1. Gere o patch completo em `pm/.staging/patch-captura.json` (`origem: "capturar"`, operação `upsert` ou `update_fields`).
  2. Execute a simulação (`dry-run`):
     ```bash
     python3 pm/scripts/pmctl.py apply pm/.staging/patch-captura.json --json
     ```
  3. Apresente o diff exato e aguarde confirmação humana antes de rodar `--commit`.
- **`medium` (2/4 ou 3/4 critérios `true` com `campos_obrigatorios_completos: true`):**
  1. Liste o rascunho proposto e destaque explicitamente cada campo `[A CONFIRMAR]` ou critério `false`.
  2. Pergunte ao usuário as informações faltantes **antes** de preparar o patch final (ou gere rascunho somente se o usuário confirmar os valores faltantes).
- **`low` (`campos_obrigatorios_completos: false`, ou 0/4–1/4 critérios `true`):**
  1. **Não gere patch nem simule mutação.**
  2. Explique quais dos 4 critérios falharam e faça de 2 a 4 perguntas diretas para desambiguar (ou oriente usar `/cz-pm-ata` se o texto for uma transcrição extensa, ou `/cz-pm-escopo` se for um briefing completo).

### 4. Confirmação humana e commit controlado

Somente após aprovação explícita do usuário sobre o diff do passo 3:
```bash
python3 pm/scripts/pmctl.py apply pm/.staging/patch-captura.json --commit --json
python3 pm/scripts/pmctl.py validate --json
```
Se o texto for apenas `[ACOMPANHAMENTO]`, registre a observação em `pm/eventos/triagem/<YYYY-MM-DD>-acompanhamento.md` (ou responda em tela se o usuário preferir não arquivar) sem alterar `pm/estado/backlog/`.

---

## Restrições obrigatórias

- **Nunca** execute `pmctl apply --commit` automaticamente mesmo quando `confidence == "high"`.
- **Nunca** apresente o score de confiança como 100% determinístico ponta a ponta (sempre exiba a nota de transparência).
- **Nunca** invente responsável, prazo ou número ausente na entrada.
- **Nunca** execute `git commit`, `git push` ou abra PR.

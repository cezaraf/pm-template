# Etapa 30 — Ata de Reunião, Decisões e Ações (`/cz-pm-ata`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Processar transcrições ou notas brutas de reunião em uma **ata imutável** (`pm/eventos/atas/YYYY-MM-DD-<tema>.md`), separando rigorosamente **decisões confirmadas** (`DEC-NNNN`) de **decisões implícitas** (`[A CONFIRMAR]`), distinguindo **ações concretas** de **acompanhamentos** (`[ACOMPANHAMENTO]`) e auditando o rascunho em contexto isolado antes da promoção.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade atual:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill ata --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se retornar `E_MODE_MISMATCH`, **interrompa imediatamente**.
2. Leia `pm/estado/projeto.json` (lista oficial de `time` e `stakeholders`), `pm/estado/backlog/` e `pm/estado/raid/` (para referenciar IDs existentes e verificar a próxima numeração `DEC-NNNN` em `pm/eventos/decisoes/`).

---

## Procedimento

### 1. Extração fiel da transcrição/notas

Analise o texto ou arquivo informado pelo usuário seguindo estritamente `_comum.md §7`:
- **Possível erro de transcrição:** nunca corrija silenciosamente termos distorcidos por ASR/transcrição; marque inline como `[POSSÍVEL ERRO DE TRANSCRIÇÃO: trecho original]`.
- **Decisões confirmadas vs. implícitas:**
  - **Confirmada:** houve aceite explícito dos participantes responsáveis na reunião → elegível para gerar evento próprio `pm/eventos/decisoes/DEC-NNNN-<tema>.md` (somente após confirmação humana no passo 4).
  - **Implícita / tentativa** (ex.: *"acho que podemos usar X"*, *"vamos ver se dá para entregar sexta"*): **NUNCA** promova para `pm/eventos/decisoes/`. Mantenha na ata marcada como `(implícita) [A CONFIRMAR]`.
- **Ações concretas vs. acompanhamentos:**
  - **Ação concreta:** verbo executável + entregável verificável + responsável real (listado em `projeto.json → time` ou `stakeholders`; se ausente, escreva `[A CONFIRMAR]` — **nunca invente responsável**, pois dispara `RESPONSAVEL_INVENTADO`) + prazo (ou `[A CONFIRMAR]`).
  - **Acompanhamento:** assunto apenas comentado sem ação fechada → marque como `[ACOMPANHAMENTO]`. **Nunca** crie card de backlog para `[ACOMPANHAMENTO]`.
- **Riscos, conflitos e premissas:**
  - Divergência sem fechamento → marque `[CONFLITO]` preservando ambas as posições.
  - Novo risco, issue ou dependência externa citada na reunião → prepare entrada de RAID (`R-NNN`, `I-NNN`, `D-NNN`) em patch separado para aprovação humana.

### 2. Rascunho em `pm/.staging/` (com IDs de rastreabilidade obrigatórios)

1. Grave o rascunho da ata em `pm/.staging/ata-<YYYY-MM-DD>-<tema>.md` utilizando **obrigatoriamente** os identificadores de seção/item exigidos pela ficha `auditor-ata`:
   - Seção `<!-- PARTICIPANTES -->` (lista fiel dos presentes e data).
   - Decisões confirmadas numeradas como `DEC-NNNN`.
   - Decisões implícitas numeradas como `DEC-IMP-NN` com `(implícita) [A CONFIRMAR]`.
   - Tabela de ações concretas com coluna obrigatória `ID` (`ACT-01`, `ACT-02`, ...), descrição, responsável e prazo.
   - Tópicos de acompanhamento numerados como `TOP-01`, `TOP-02`, ... com `[ACOMPANHAMENTO]`.
   - Riscos/impedimentos numerados como `R-NNN` / `D-NNN` / `I-NNN`.
2. Se houver mutações em `pm/estado/` (novos itens de RAID ou atualizações de backlog originadas de ações confirmadas), grave o patch em `pm/.staging/patch-ata.json` (`origem: "ata"`, operações `upsert`/`update_fields`) e valide em dry-run:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-ata.json --json
   ```

### 3. Auditoria isolada (`cz-pm-auditor` + ficha `auditor-ata`)

1. Delegue ao agente isolado `cz-pm-auditor` com a ficha `pm/prompts/fichas/auditor-ata.md`, passando **apenas os arquivos brutos** (nunca resumos da sessão atual): a transcrição/notas originais, `pm/estado/projeto.json`, os arquivos brutos em `pm/estado/raid/*.json`, e o rascunho `pm/.staging/ata-<YYYY-MM-DD>-<tema>.md`.
2. Salve o JSON retornado em `pm/.staging/achados-ata.json`.
3. Se `veredito` for `BLOQUEADO` (`P0`) ou `PRECISA_AJUSTES` (`P1`), corrija todos os achados `P0`/`P1` no rascunho e reaudite antes de prosseguir.
4. Se subagentes isolados não estiverem disponíveis no ambiente, registre no topo da ata: `Isolamento: não aplicado ([motivo])`.

### 4. Confirmação humana e promoção imutável

1. Apresente ao usuário:
   - O rascunho da ata e o parecer do `cz-pm-auditor`.
   - A lista de decisões confirmadas que gerarão `DEC-NNNN` (distintas das `[A CONFIRMAR]`).
   - O diff do `pmctl apply` (se houver patch de backlog/RAID).
2. Somente após aprovação explícita do usuário:
   - Promova a ata para `pm/eventos/atas/<YYYY-MM-DD>-<tema>.md` (verificando antes que o arquivo de destino **não existe**).
   - Para cada decisão confirmada aprovada, crie `pm/eventos/decisoes/DEC-NNNN-<tema>.md` (sempre novo arquivo, nunca sobrescrevendo existente).
   - Se houver patch aprovado, execute:
     ```bash
     python3 pm/scripts/pmctl.py apply pm/.staging/patch-ata.json --achados pm/.staging/achados-ata.json --commit --json
     ```
   - Valide estado e integridade de eventos:
     ```bash
     python3 pm/scripts/pmctl.py validate --json
     python3 pm/scripts/pmctl.py check-events --worktree --json
     ```

---

## Restrições obrigatórias

- **Nunca** promova decisão `(implícita)` para `pm/eventos/decisoes/`.
- **Nunca** invente responsável, data ou número ausente na transcrição.
- **Nunca** sobrescreva uma ata ou decisão já existente em `pm/eventos/`.
- **Nunca** execute `git commit`, `git push` ou abra PR.

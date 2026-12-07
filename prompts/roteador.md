# Roteador PM-as-Code (`/cz-pm`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Inspecionar o estado real do projeto via `pmctl` e recomendar **o próximo comando seguro** sem inventar métricas, datas ou pendências.

---

## Pré-condições

1. Verifique a versão do motor determinístico:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   ```
   - Se `pm/scripts/pmctl.py` ainda não existir no repositório atual, informe que o projeto ainda não foi inicializado e oriente o usuário a executar `/cz-pm-setup`.
2. Execute o roteador determinístico:
   ```bash
   python3 pm/scripts/pmctl.py next --json
   ```
3. Se `pm/estado/projeto.json` existir, execute também a validação estrutural:
   ```bash
   python3 pm/scripts/pmctl.py validate --json
   ```

---

## Procedimento

1. **Se `pm/estado/projeto.json` não existir:**
   - Apresente o diagnóstico devolvido por `pmctl next --json` e recomende `/cz-pm-setup`.
   - Informe se o diretório `sdd/` foi detectado no repositório (sugerindo `modo: "integrado"` caso exista, ou `standalone` / `portfolio` caso contrário).
2. **Se `pmctl validate --json` retornar `ok: false`:**
   - Liste todos os erros (`code`, `path`, `msg`) devolvidos pelo `pmctl` **antes** de sugerir qualquer nova etapa operacional.
   - Priorize a correção dos erros estruturais/de integridade antes de avançar.
3. **Se o estado estiver válido:**
   - Exiba o resumo do modo (`integrado` | `standalone` | `portfolio`), trilha (`lean` | `squad` | `programa`) e gatilhos ativos (`dados_pessoais`, `prazo_regulatorio`, `dependencia_externa`).
   - Apresente o `proximo_comando` e a lista ordenada de `pendencias` devolvidas por `pmctl next --json`.
   - **Verificação de disponibilidade (obrigatória):** consulte `skills_instaladas` e `proximo_comando_instalado` retornados por `pmctl next --json` (ou verifique quais arquivos existem em `pm/prompts/*.md`):
     - Se `proximo_comando_instalado == false`, avise explicitamente que a etapa recomendada ainda não está instalada nesta versão do template e apresente `proximo_comando_disponivel` como próxima ação executável imediatamente.
     - Exiba no menu **apenas** a interseção entre os comandos permitidos no `modo` do projeto e os prompts realmente presentes em `pm/prompts/`:
       - **`integrado` / `standalone`**: subconjunto instalado de `/cz-pm-setup`, `/cz-pm-okrs`, `/cz-pm-escopo`, `/cz-pm-priorizar`, `/cz-pm-planejar`, `/cz-pm-compliance`, `/cz-pm-ata`, `/cz-pm-status`, `/cz-pm-saude`, `/cz-pm-fechar-ciclo`, `/cz-pm-capturar`.
       - **`portfolio`**: subconjunto instalado de `/cz-pm-setup`, `/cz-pm-okrs`, `/cz-pm-portfolio`, `/cz-pm-ata`, `/cz-pm-status`, `/cz-pm-capturar`.
4. **Se o usuário passou um contexto livre nos argumentos** (ex.: colou uma mensagem, risco ou pedido):
   - Sugira o comando exato correspondente (ex.: `/cz-pm-capturar`, `/cz-pm-ata`, `/cz-pm-escopo`) e aguarde confirmação antes de executar mutações.

---

## Restrições obrigatórias

- **Nunca** altere arquivos em `pm/estado/`, `pm/eventos/` ou `pm/metricas/` durante o roteador.
- **Nunca** exiba números operacionais, prazos ou contagens que não tenham vindo do JSON do `pmctl`.
- **Nunca** execute `git commit`, `git push` ou abra PR.

# Integração unidirecional com o `sdd-template`

Este documento formaliza o contrato de integração entre o **`pm-template`** e o **`sdd-template`**.

> **Regra arquitetural central:** a dependência é estritamente **unidirecional**. O `sdd-template` não conhece nem depende do `pm-template`. Toda a lógica de leitura e rastreabilidade mora no lado PM.

---

## 1. Isolamento de namespaces e arquivos

| Aspecto | `sdd-template` (dono exclusivo) | `pm-template` (dono exclusivo) |
| --- | --- | --- |
| Pasta raiz no projeto | `sdd/` e `.compozy/` | `pm/` |
| Contexto | `sdd/contexto-projeto.md` (domínio, papéis, legado, SLAs, compliance) | `pm/estado/projeto.json` (modo, trilha, fuso, cadência, time, capacidade, stakeholders, gatilhos) |
| Bloco no `AGENTS.md` | `<!-- sdd-template:begin -->` … `<!-- sdd-template:end -->` | `<!-- pm-template:begin -->` … `<!-- pm-template:end -->` |
| Prefixo de comandos | `SDD_PREFIX=cz` (`/cz-criar-prd`, `/cz-iniciar-incremento`, ...) | `PM_PREFIX=cz-pm` (`/cz-pm`, `/cz-pm-escopo`, `/cz-pm-planejar`, ...) |
| Agentes isolados | `cz-auditor-especificacao`, `cz-revisor-implementacao`, `cz-qa` | `cz-pm-auditor`, `cz-pm-curador`, `cz-pm-critico` |
| Trilhas de rigor | `small` / `medium` / `large` (por incremento) | `lean` / `squad` / `programa` (por contexto organizacional) |

**Regra de propriedade:**
- O `pm-template` **lê** `sdd/contexto-projeto.md` quando existir, mas **nunca escreve** nesse arquivo (escritor único: `05-instalar-rules-skills.md` do SDD).
- O `sdd-template` não lê nem modifica nada em `pm/`.

---

## 2. Contrato de leitura do `sdd-template` (inventariado em `sdd-template@1.1.0`, commit `ec67f91`)

No modo `integrado`, cada item em `pm/estado/backlog/<ID>.json` usa o campo opcional **`sdd_slug`** (padrão `^[a-z0-9][a-z0-9-]*$`), nunca um caminho fixo — porque o incremento move de `sdd/incrementos/<slug>/` para `sdd/historico/YYYY-MM-DD-<slug>/` ao ser consolidado.

```json
{
  "sdd_slug": "alerta-spo2-critico"
}
```

### Resolução de `sdd_slug` (`pmctl_lib/sdd_bridge.py`)
1. Procura `sdd/incrementos/<slug>/incremento.yaml` (ativo).
2. Procura `sdd/historico/YYYY-MM-DD-<slug>/incremento.yaml` (arquivado).
3. Se o mesmo `sdd_slug` existir **simultaneamente** em `sdd/incrementos/` e `sdd/historico/`, retorna erro **`E_REF`** (estado inconsistente no repositório).
4. Se existir em mais de um diretório de `sdd/historico/`, usa o mais recente pela data `YYYY-MM-DD` (emitindo aviso se houver duplicata).

### Subconjunto YAML estrito (stdlib puro — sem PyYAML)
O `pmctl` não utiliza parser YAML externo. O leitor em `pmctl_lib/sdd_bridge.py` lê **exclusivamente escalares de primeiro nível** em `incremento.yaml`:

- `id` (obrigatório): slug kebab-case do incremento (`^[a-z0-9][a-z0-9-]*$`)
- `status` (obrigatório): `proposto | especificado | em_execucao | consolidado | bloqueado`
- `criado_em` (obrigatório): data ISO `YYYY-MM-DD`
- `rigor` (opcional): `small | medium | large`

> **Limitação declarada:** listas YAML (como `dominios`), mapas aninhados e blocos multilinha são deliberadamente ignorados pelo leitor. Se qualquer campo obrigatório (`id`, `status`, `criado_em`) estiver ausente ou malformado, o leitor falha com `E_SCHEMA`.

### Mapeamento canônico de status (`sdd` → `pm`)

| `status` em `incremento.yaml` | Localização | Status sugerido no item de backlog PM |
| --- | --- | --- |
| `proposto` | `sdd/incrementos/<slug>/` | `refinando` |
| `especificado` | `sdd/incrementos/<slug>/` | `pronto` |
| `em_execucao` | `sdd/incrementos/<slug>/` | `em_progresso` |
| `bloqueado` | `sdd/incrementos/<slug>/` | `bloqueado` |
| `consolidado` | `sdd/historico/YYYY-MM-DD-<slug>/` | `concluido` |

> O `pm-template` **nunca altera `sdd/`**; o mapeamento acima gera apenas propostas de patch em `pm/.staging/` aplicadas via `pmctl apply`.

---

## 3. Fronteira de granularidade (Escopo M1 vs. Discovery/PRD/BDD do SDD)

- **PM (`20-escopo.md`):** responde *o quê, por quê, para quando e quanto vale* (Épico → Feature → User Story, INVEST, stakeholders, conflitos, dependências).
- **SDD (`00`–`10`):** responde *como especificar, construir, auditar, testar e consolidar no contrato vivo*.

| Modo (`projeto.json → modo`) | Comportamento de `20-escopo.md` |
| --- | --- |
| `integrado` | Gera critérios de aceite observáveis de alto nível e **não gera arquivos `.feature` Gherkin**, delegando `SCN-NNN` ao passo `03-criar-tasks.md` do SDD. |
| `standalone` | Gera critérios de aceite completos em **Gherkin** (mínimo: 1 happy path + 1 edge case por User Story). |

---

## 4. Paridade de tags e protocolo

As tags de ambiguidade, as 4 flags de alucinação e os 5 anti-padrões em `prompts/_comum.md` seguem a convenção de `sdd-template@1.1.0` (`ec67f91`), verificada por teste automatizado quando `SDD_TEMPLATE_PATH` aponta para um checkout do `sdd-template`.

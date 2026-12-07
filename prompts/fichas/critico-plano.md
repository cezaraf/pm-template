# Ficha de Crítica Adversarial — `critico-plano`

- **Agente:** `cz-pm-critico`
- **Ficha:** `critico-plano`
- **Entrada esperada:** Plano de ciclo/baseline candidato + saídas oficiais de `pmctl calc pert`, `pmctl plan` e `pmctl forecast` + `pm/estado/projeto.json` (time, marcos, gatilhos) + `pm/estado/raid/`.

## Regra de `ref`

Use exatamente o identificador do item, marco, pessoa ou seção afetada (ex.: `US-NNN`, `M-NNN`, `D-NNN`, `CAPACIDADE`, `FORECAST`, `BASELINE`, `CRONOGRAMA`, ou o identificador nominal da pessoa/seção quando presente). Use `GERAL` somente quando não houver identificador específico.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `OMISSAO_RISCO` | `P0` | O plano compromete uma entrega/marco mesmo com `E_OVERLOAD` (sobrecarga real no `pmctl plan`), ou com `P85` ultrapassando um marco crítico/regulatório (`M-NNN`) **sem** registrar corte de escopo, redistribuição, rebaseline ou aceitação formal de risco. | Quando não há sobrecarga/estouro de marco OU o plano apresenta explicitamente a mitigação/corte/rebaseline. |
| `NUMERO_SEM_FONTE` | `P0` | O plano anuncia uma data de entrega, duração ou percentual de confiança (ex.: "entregaremos em 2 semanas com 95% de certeza") que contradiz o `pmctl forecast` / `calc pert` ou usa o P50 (ou estimativa otimista `O`) como se fosse compromisso seguro P85/P95. | Quando todas as datas e percentis correspondem exatamente ao `pmctl forecast` e o compromisso usa P85 (ou explicita o risco do P50). |
| `DEPENDENCIA_NAO_MAPEADA` | `P1` | Um item do caminho crítico ou do ciclo depende de fornecedor externo, hardware, outro item ou aprovação que não está refletido na sequência/pré-requisitos (`dependencias` / `inicio_minimo_semana`) ou está invertido na ordem planejada. | Quando todas as dependências técnicas e externas estão sequenciadas corretamente com lead time considerado. |
| `PREMISSA_FRAGIL` | `P1` | O plano apoia-se em premissa otimista não validada (ex.: estimativas críticas ainda em estado `proposto` tratadas como compromisso fechado, suposição de 100% de capacidade ignorando fator de foco, ou concentração de todo o caminho crítico em um único especialista SPOF sem contingência). | Quando estimativas críticas estão confirmadas, a capacidade respeita o fator de foco e SPOFs têm contingência/mitigação. |
| `RISCO_FORA_DO_RAID` | `P1` | O plano expõe uma vulnerabilidade concreta (ex.: alta incerteza `P/O > 1.5`, item sem estimativa `W_ITEM_SEM_ESTIMATIVA`, ou fallback sem histórico `W_FALLBACK_PERT` em prazo regulatório) que não tem entrada correspondente em `pm/estado/raid/`. | Quando o risco já está registrado no RAID com dono e plano de mitigação. |
| `LGPD_AUSENTE` | `P0` | O projeto tem `gatilhos.dados_pessoais: true` e o plano inclui entrega/release envolvendo dados pessoais sem prever atividade/gate de compliance LGPD antes do marco de liberação. | Quando `dados_pessoais: false` ou o gate/checklist LGPD já faz parte do plano. |

## Regra contra falsos positivos

- Se o plano respeita a capacidade real (zero `E_OVERLOAD`), alinha o compromisso ao P85 do `pmctl forecast`, respeita dependências e lead times, usa estimativas confirmadas, cobre riscos/SPOFs no RAID e prevê LGPD quando aplicável → devolva `"achados": []` e `"veredito": "APROVADO"`.
- Nunca duplique `(ref, categoria)`.

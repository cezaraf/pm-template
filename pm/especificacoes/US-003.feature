# language: pt
Funcionalidade: Instalação idempotente e sem vazamento do pm-template (US-003)

  Cenário: Instalar em projeto alvo sem vazar pm/ de dogfooding do template
    Dado que o repositório template possui dogfooding ativo em pm/estado/projeto.json
    Quando o operador executa ./install.sh --project /tmp/projeto-alvo
    Então o diretório /tmp/projeto-alvo/pm/prompts/_comum.md é criado
    E /tmp/projeto-alvo/pm/scripts/pmctl.py responde com ok=true em version --json
    E nenhum arquivo de pm/estado, pm/eventos, pm/metricas ou pm/publicado do template é copiado

  Cenário: Reexecução idempotente preservando bloco SDD em AGENTS.md
    Dado que /tmp/projeto-alvo/AGENTS.md contém um bloco sdd-template
    Quando o operador executa ./install.sh --project /tmp/projeto-alvo duas vezes seguidas
    Então o hash de toda a árvore do projeto alvo é idêntico entre a primeira e a segunda execução
    E o bloco sdd-template original permanece intacto em AGENTS.md

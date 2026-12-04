# AutoTech — melhorias de robustez e organização

## Resumo

Esta branch reúne as cinco fases solicitadas: configuração de deploy no Render, correções de cadastro, migrações SQLite, organização do backend Flask, controles de segurança, interface modular responsiva e automação de qualidade. O backend permanece compatível com `python app.py` e com `gunicorn app:app`.

## Alterações

- Provisionamento Render/Gunicorn, health check, segredo obrigatório em produção e scripts com finais de linha definidos.
- Cadastro e listagem de clientes; migrações versionadas para preço, estoque mínimo, prazo, atualização, avaliações e vínculos de usuário.
- Criação de projetos com baixa de estoque atômica, reposição autorizada, custo estimado e backup sem hashes de senha.
- Factory `create_app()`, Blueprints, permissões por perfil, CSRF, rate limit de login, cookies e cabeçalhos de segurança.
- Interface sem etapa de build com módulos ES, navegação responsiva, filtros, painel, drawer de projetos, materiais, Cérebro e alternância de tema.
- Pytest, Ruff, workflow de CI, changelog, guia de contribuição e variáveis de ambiente de exemplo.

## Validação

- `py app.py` e `GET /healthz`.
- `pytest -q`.
- `ruff check .`.
- Verificação manual no navegador em 360 px e no desktop, incluindo login, cadastro de cliente, sugestão de projeto e drawer.

## Fora do escopo / pendências

Os três documentos `docs/ARQUITETURA.md`, `docs/API.md` e `docs/DECISOES.md` não foram criados. Os critérios também exigiam que nada dentro de `docs/` fosse alterado; para respeitar essa restrição, o PDF e toda a pasta foram preservados.

## Riscos conhecidos

- A limitação de tentativas de login é em memória e por processo; reinicializações limpam a contagem. Distribuição com múltiplos workers exigiria um armazenamento compartilhado.
- O SQLite e os dados de demonstração são adequados ao contexto acadêmico, mas precisam de uma estratégia de armazenamento persistente e backups operacionais para produção no Render.
- Avaliação foi mantida no esquema, mas a tela e o fluxo de avaliação foram cortados do escopo conforme a ordem de corte indicada.
- A chave Anthropic continua opcional; análise por regras funciona sem configuração, enquanto chamadas externas dependem da disponibilidade do provedor.

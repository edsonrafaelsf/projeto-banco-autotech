# Changelog

## Unreleased

- Corrigida a inicialização para Render/Gunicorn e exigido segredo de sessão em produção.
- Adicionado cadastro de clientes, migrações SQLite, custo estimado e operações transacionais de estoque.
- Separado o backend em fábrica Flask e Blueprints, com autorização por perfil, CSRF, limitação de login e health check.
- Modernizada a interface responsiva com módulos ES, filtros, estoque, tema claro/escuro e grafo de status.
- Adicionados testes automatizados, Ruff e CI com GitHub Actions.

# Rota Comum PE — guia rápido do VS Code

## Abrir e executar

1. Abra esta pasta no VS Code.
2. No terminal, execute `py -m pip install -r requirements.txt` (ou `python -m pip ...`).
3. Execute `py app.py` e acesse <http://127.0.0.1:5000>.
4. Pesquise sem conta; crie uma conta para reservar e acompanhar atendimentos.

Também é possível usar `iniciar.bat` no Windows ou `./iniciar.sh` no Linux/macOS. A configuração F5 inicia o Flask localmente.

## Arquivos úteis

- `app.py` — aplicação Flask e API.
- `schema.sql` / `schema_postgres.sql` — tabelas, chaves, índices e view.
- `seed.sql` — centros e ações fictícios de demonstração.
- `consultas.sql` — exemplos de consultas relacionais.
- `static/index.html` — interface.
- `render.yaml` e `README.md` — deploy, variáveis e roteiro de apresentação.
- `tests/test_app.py` — testes da API.

Por padrão, o SQLite fica em `rota_comum_pe.db`. Para ver as tabelas, abra esse arquivo com uma extensão SQLite. Em produção, configure `DATABASE_URL` para PostgreSQL no Render.

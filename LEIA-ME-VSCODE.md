# Projeto Banco de Dados — AutoTech

Pasta pronta para abrir no VS Code.

## Abrir
- VS Code: **Arquivo > Abrir Pasta...** e escolha esta pasta, ou dê dois cliques em `projeto-banco-de-dados.code-workspace`.
- Aceite instalar as extensões recomendadas (Python e SQLite Viewer).

## Rodar
1. **Terminal > Executar Tarefa... > 1. Instalar dependências**
2. **Terminal > Executar Tarefa... > 2. Iniciar servidor**
3. Abra http://127.0.0.1:5000 e clique em **Cadastrar** (o primeiro usuário vira Admin).
Ou use **F5** (Executar e Depurar > AutoTech (Flask)).

## Onde está cada coisa
- `app.py` — servidor Flask e API
- `schema.sql` e `seed.sql` — banco de dados (tabelas, índice, view e dados de exemplo)
- `static/index.html` — interface
- `docs/AutoTech-Documentacao.pdf` — documentação para impressão
- `web/` — versões em página única (pública e do claude.ai)
- `README.md` — guia completo, inclusive a chave de IA opcional

Para ver as tabelas no VS Code: rode o servidor uma vez e abra `autotech.db` com a extensão SQLite Viewer.

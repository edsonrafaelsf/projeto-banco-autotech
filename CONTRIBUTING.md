# Contribuindo

## Fluxo de branches e Pull Request

1. Parta da branch `main` atualizada.
2. Crie uma branch curta, por exemplo `feature/nome-da-mudanca` ou `fix/nome-do-ajuste`.
3. Faça commits pequenos usando Conventional Commits em português: `feat:`, `fix:`, `docs:`, `test:`, `refactor:` ou `chore:`.
4. Abra um Pull Request para `main`, descreva o comportamento alterado e associe a validação executada.
5. Não inclua arquivos locais de banco, credenciais ou dados de clientes.

## Ambiente e testes

Use Python 3.12. No Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt -r requirements-dev.txt
ruff check .
py -m pytest -q
py app.py
```

No Linux:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-dev.txt
ruff check .
python -m pytest -q
python app.py
```

Os testes usam um banco SQLite temporário. A inicialização normal cria `autotech.db`, aplica as migrações pendentes e carrega os dados de exemplo somente em banco novo.

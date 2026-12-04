# AutoTech

Sistema Flask + SQLite para acompanhar clientes, projetos, profissionais, materiais e notas relacionadas. A interface é HTML, CSS e JavaScript nativo, sem etapa de build.

## Requisitos

- Python 3.12
- Navegador atualizado

## Rodar localmente

No Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

No Linux:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Abra <http://127.0.0.1:5000>. Alternativamente, use `iniciar.bat` no Windows ou `./iniciar.sh` no Linux.
Um banco novo é criado em `autotech.db`, recebe as migrações de `migrations/` e carrega `seed.sql` uma única vez. Bancos existentes são migrados sem recarregar os dados de exemplo.

O primeiro usuário cadastrado se torna Admin. O Admin pode associar contas de Cliente e Profissional aos respectivos registros por `PATCH /api/usuarios/<id>`.

## Configuração

Copie `.env.example` para `.env` e ajuste as variáveis conforme necessário. O aplicativo não carrega `.env` automaticamente; defina as variáveis no ambiente do processo ou no painel do provedor.

| Variável | Uso |
| --- | --- |
| `AUTOTECH_DB` | Caminho do arquivo SQLite (padrão: `autotech.db`) |
| `AUTOTECH_ENV` | Defina `production` em produção |
| `AUTOTECH_SECRET` | Segredo da sessão; obrigatório em produção |
| `PORT` | Porta HTTP local (padrão: `5000`) |
| `ANTHROPIC_API_KEY` | Chave opcional para análise e respostas por IA |
| `AUTOTECH_MODELO` | Modelo Anthropic opcional |

Sem `ANTHROPIC_API_KEY`, a análise usa regras locais e o Cérebro exibe o contexto encontrado.

## Testes e lint

Instale as dependências de desenvolvimento e execute:

```powershell
py -m pip install -r requirements-dev.txt
py -m pytest -q
py -m ruff check .
```

No Linux, use `python -m pip`, `python -m pytest -q` e `python -m ruff check .`.

## Deploy no Render

O `render.yaml` configura um Web Service Python gratuito, Python 3.12.3, instalação de `requirements.txt`, Gunicorn com um worker e `/healthz`. `AUTOTECH_SECRET` é gerado pelo Render e `AUTOTECH_ENV=production` ativa cookies seguros e a validação de segredo.

O banco SQLite local do Render pode não sobreviver a substituições ou reinicializações do serviço gratuito. Para produção com dados persistentes, configure armazenamento persistente compatível ou migre para um banco gerenciado.

## Demonstração estática

`netlify.toml` publica a versão existente em `web/`. Essa demonstração mantém os dados no navegador de cada visitante; não usa o backend Flask. Para compartilhar dados reais, publique o backend e configure uma persistência apropriada.

## Estrutura

```text
app.py                 entrada WSGI compatível com Gunicorn
app/                   fábrica Flask, Blueprints e serviços
migrations/            migrações SQLite ordenadas
schema.sql             esquema inicial histórico
seed.sql               dados de demonstração para banco novo
static/index.html      interface
static/css/            estilos e temas
static/js/             módulos ES e telas
tests/                 testes do Flask com banco temporário
requirements.txt       dependências de produção
requirements-dev.txt   pytest e Ruff
```

Para recriar um banco de demonstração, pare o servidor e remova somente o arquivo `autotech.db`; ele será criado novamente no próximo início.

# AutoTech — versão local

Ponte entre clientes e profissionais de qualquer serviço, com IA e um "cérebro" de notas ligadas (estilo Obsidian).
Roda 100% na sua máquina: Python + Flask + SQLite. Não precisa instalar servidor de banco de dados.

## Requisitos
- Python 3.12 (https://www.python.org/downloads/)
- Um navegador (Chrome, Firefox, Edge)

## Como rodar
**Windows:** dê dois cliques em `iniciar.bat`.
**Linux/macOS:** no terminal, `./iniciar.sh`.

Depois abra **http://127.0.0.1:5000** no navegador. Na primeira execução o banco `autotech.db` é criado
com `schema.sql` (tabelas) e `seed.sql` (dados de exemplo).

Manualmente no Windows: `py -3.12 -m venv .venv`, ative com `.\.venv\Scripts\Activate.ps1` (PowerShell) ou `.\.venv\Scripts\activate.bat` (Prompt de Comando), instale com `py -m pip install -r requirements.txt` e inicie com `py app.py`.
No Linux/macOS, use `python3.12 -m venv .venv`, ative `.venv/bin/activate` e então instale as dependências e execute `python app.py`.

## Primeiro acesso
Clique em **Cadastrar**. O **primeiro usuário cadastrado vira Admin**; os seguintes escolhem Cliente ou Profissional.

## IA (opcional)
Sem chave, a análise de pedidos usa regras simples e o Cérebro mostra o contexto encontrado.
Para usar IA de verdade, defina a chave antes de iniciar:
- Windows (cmd): `set ANTHROPIC_API_KEY=sua-chave`
- Linux/macOS: `export ANTHROPIC_API_KEY=sua-chave`

Opcional: `AUTOTECH_MODELO` (modelo), `PORT` (porta), `AUTOTECH_SECRET` (chave das sessões). Em produção (`AUTOTECH_ENV=production`), `AUTOTECH_SECRET` é obrigatório.

## Deploy no Render
O repositório inclui `render.yaml` e `Procfile`. O Render instala `requirements.txt` e executa Gunicorn; `AUTOTECH_SECRET` é gerado pelo Render. Para produção, o backend também exige `AUTOTECH_ENV=production`.

## Demonstração pública no Netlify
O arquivo `netlify.toml` configura a publicação estática da pasta `web`, e sua página inicial redireciona para `web/index-publico.html`. O Netlify pode publicar o repositório conectado ou receber a pasta `web` em um deploy manual.

Essa versão pública salva os dados no navegador de cada visitante; alterações não são compartilhadas entre pessoas. O servidor Flask e o SQLite locais não são executados pelo Netlify. Para compartilhar dados reais, será necessário hospedar o backend e usar um banco de dados acessível pela internet.

## Estrutura
```
autotech/
  app.py            servidor Flask e API REST
  schema.sql        criação das tabelas, índice e view
  seed.sql          dados de exemplo
  static/index.html interface (HTML, CSS e JS)
  iniciar.bat/.sh   scripts de execução
  requirements.txt  dependências (Flask)
  autotech.db       banco (criado na primeira execução)
```

## Zerar o banco
Pare o servidor, apague `autotech.db` e inicie de novo.

## Segurança
Feito para uso local: escuta apenas em 127.0.0.1, senhas guardadas com hash e sessão assinada.
Para uso em rede ou internet, troque `AUTOTECH_SECRET`, use HTTPS e um servidor de produção (por exemplo, gunicorn ou waitress).

# Rota Comum PE

MVP social para aproximar moradores, estudantes, pessoas idosas e agentes comunitários de centros de apoio, reforço escolar, ações culturais, inclusão digital/maker e iniciativas de acolhimento em Pernambuco. A proposta se inspira na integração entre tecnologia, educação, cultura e saberes locais observada no REC'n'Play; não é uma iniciativa oficial nem afiliada ao evento.

## Executar localmente

Requisitos: Python 3.10+ e navegador.

**Windows:** execute `iniciar.bat`.
**Linux/macOS:** execute `./iniciar.sh`.

Ou instale e inicie manualmente:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abra <http://127.0.0.1:5000>. O primeiro acesso pode pesquisar sem conta. Para reservar uma vaga, crie uma conta ou entre; a senha precisa ter pelo menos 8 caracteres. O banco SQLite local `rota_comum_pe.db` é criado e recebe dados demonstrativos na primeira execução. Se existir apenas a base legada `autotech.db`, ela continua sendo usada e os usuários antigos são migrados, sem apagar as tabelas anteriores.

## Busca e inteligência artificial

Descreva a necessidade em linguagem simples e, se quiser, informe o bairro. A recomendação combina assunto/categoria, bairro, horários e vagas abertas, e apresenta o motivo de cada correspondência. A filtragem de vagas e a regra de não duplicar participações ativas são sempre aplicadas pelo servidor, mesmo se a IA externa estiver ativada.

Sem chave, o MVP usa regras locais de correspondência e continua funcional. Para integrar a API Anthropic, configure `ANTHROPIC_API_KEY`; opcionalmente, `AUTOTECH_MODELO` escolhe o modelo. Se a chamada externa falhar, o servidor registra o problema e mantém as recomendações locais. Não envie dados pessoais sensíveis no texto da busca.

Variáveis locais opcionais:

| Variável | Uso |
| --- | --- |
| `PORT` | Porta HTTP; padrão `5000` localmente e definida pelo Render em produção |
| `DATABASE_URL` | URL PostgreSQL; quando informada, substitui o SQLite |
| `AUTOTECH_DB` | Caminho alternativo para o SQLite local |
| `SECRET_KEY` | Chave de assinatura das sessões; em local há uma chave de desenvolvimento |
| `SESSION_COOKIE_SECURE` | Use `true` sob HTTPS |
| `ANTHROPIC_API_KEY` | Ativa o ranqueamento opcional pela API Anthropic |
| `AUTOTECH_MODELO` | Modelo Anthropic; padrão `claude-sonnet-4-5` |

O arquivo `.env.example` lista as variáveis sem credenciais. Arquivos `.env`, bancos locais e segredos estão excluídos pelo `.gitignore`.

## Banco de dados e relacionamentos

O esquema é descrito em [schema.sql](./schema.sql) (SQLite) e [schema_postgres.sql](./schema_postgres.sql) (PostgreSQL). O bootstrap idempotente cria as tabelas/índices/views e aplica os dados de exemplo de [seed.sql](./seed.sql); ao encontrar uma base local antiga do AutoTech, a aplicação executa [migrations/001_migrar_usuarios_autotech.sql](./migrations/001_migrar_usuarios_autotech.sql), preserva as tabelas antigas e migra usuários e hashes de senha para `usuarios`.

Entidades principais:

- `usuarios` (**PK** `id_usuario`): conta, perfil e bairro.
- `centros_apoio` (**PK** `id_centro`): centro, endereço, bairro e acessibilidade.
- `servicos_acoes` (**PK** `id_servico`, **FK** `id_centro`): serviço/ação, categoria, horários e capacidade.
- `atendimentos` (**PK** `id_atendimento`, **FKs** `id_usuario`, `id_servico`): participação e histórico de status.

Cardinalidades: um centro oferece muitas ações (**1:N**); um usuário pode ter muitos atendimentos (**1:N**); uma ação pode receber muitos atendimentos (**1:N**). Chaves estrangeiras, limites de capacidade e estados permitidos são validados no banco. Um índice único parcial permite somente um atendimento `Solicitado`/`Confirmado` por pessoa e ação. A reserva decrementa vagas condicionalmente na mesma transação; cancelamento reabre uma vaga, sem ultrapassar a capacidade total.

Consultas para listagem com `JOIN`, agregação `COUNT`/`GROUP BY`, histórico e atualização transacional de vagas estão em [consultas.sql](./consultas.sql). A aplicação publica ainda `GET /api/centros`, `GET /api/servicos`, `POST /api/recomendar`, `POST /api/atendimentos` e `GET /api/atendimentos`.

Os registros de centros, endereços, contatos, horários e vagas do seed são fictícios/demonstrativos. Confirme e substitua-os por dados de parceiros reais antes de divulgar o serviço ao público.

## Deploy no Render

O [render.yaml](./render.yaml) define o serviço web, instalação de dependências, Gunicorn, health check e variáveis de ambiente. O processo escuta `0.0.0.0:$PORT`; `DATABASE_URL` ativa PostgreSQL e o fallback local é SQLite.

1. Conecte o repositório ao Render e crie o Web Service a partir do Blueprint.
2. Crie ou selecione um banco PostgreSQL no Render e informe a **Internal Database URL** do banco como `DATABASE_URL` no serviço web. Use o mesmo workspace/região para conexão interna.
3. Confira se `SECRET_KEY` foi gerada e mantenha `SESSION_COOKIE_SECURE=true` para HTTPS.
4. Opcionalmente, cadastre `ANTHROPIC_API_KEY`; sem ela as regras locais seguem funcionando.
5. Após o deploy, confira `/health` e a página inicial.

Não mantenha dados reais no SQLite do serviço hospedado: o disco do Web Service pode ser efêmero. O SQLite é apenas fallback de desenvolvimento; PostgreSQL persistente é necessário em produção. Não publique a senha do banco nem a chave de IA no GitHub.

## Roteiro de apresentação (3–4 minutos)

1. **Problema e proposta (30 s):** há pessoas que não sabem onde encontrar reforço, inclusão digital, acolhimento ou atividades culturais no próprio território. A Rota Comum PE organiza esse caminho em uma busca simples.
2. **Demonstração de IA (60 s):** pesquisar “preciso de reforço de matemática à tarde na Várzea”; mostrar categoria, bairro, horários, vagas e a explicação da recomendação. Explicar que a IA opcional ajuda a ranquear, enquanto as regras locais e a disponibilidade são validadas pelo sistema.
3. **Participação e inclusão (45 s):** criar conta, reservar uma vaga, mostrar que as vagas diminuem e que uma participação ativa duplicada é bloqueada; cancelar e mostrar a vaga devolvida. Destacar perfis e o foco em acessibilidade e territórios.
4. **Banco relacional (45 s):** explicar `usuarios → atendimentos ← servicos_acoes ← centros_apoio`, PKs, FKs, cardinalidades 1:N, consulta com `JOIN`/`GROUP BY` e o índice que protege reservas duplicadas.
5. **REC'n'Play e impacto (30 s):** relacionar tecnologia acessível, educação, saberes/cultura locais e atividades maker com a colaboração comunitária. São inspirações e dados de demonstração, não uma parceria oficial.
6. **Deploy e próximos passos (20 s):** mostrar Render, PostgreSQL e `/health`; mencionar validação de centros reais, horários, acessibilidade e encaminhamentos com organizações locais.

## Arquivos principais

- `app.py` — Flask, autenticação, busca/recomendação, reservas e integração de banco/IA.
- `static/index.html` — interface web responsiva.
- `schema.sql`, `schema_postgres.sql`, `migrations/`, `seed.sql`, `consultas.sql` — esquemas, migração, carga demonstrativa e consultas SQL.
- `render.yaml` — configuração de deploy no Render.
- `tests/test_app.py` — testes de recomendação, entradas inválidas, vagas e duplicidade.

Execute os testes com `python -m unittest discover -s tests`.

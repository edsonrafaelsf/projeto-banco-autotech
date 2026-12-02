PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
  id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  senha_hash TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK (perfil IN ('Morador','Estudante','Pessoa idosa','Educador','Agente comunitário')),
  bairro TEXT,
  data_cadastro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS centros_apoio (
  id_centro INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE,
  descricao TEXT NOT NULL,
  endereco TEXT NOT NULL,
  bairro TEXT NOT NULL,
  cidade TEXT NOT NULL DEFAULT 'Recife',
  telefone TEXT,
  acessibilidade TEXT NOT NULL DEFAULT 'Consulte o centro',
  ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
  data_cadastro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS servicos_acoes (
  id_servico INTEGER PRIMARY KEY AUTOINCREMENT,
  id_centro INTEGER NOT NULL REFERENCES centros_apoio(id_centro),
  nome TEXT NOT NULL,
  categoria TEXT NOT NULL CHECK (categoria IN (
    'Educação','Cultura e saberes','Inclusão digital e maker',
    'Acolhimento e cidadania','Apoio comunitário'
  )),
  descricao TEXT NOT NULL,
  dias_horarios TEXT NOT NULL,
  vagas_total INTEGER NOT NULL CHECK (vagas_total >= 0),
  vagas_disponiveis INTEGER NOT NULL CHECK (
    vagas_disponiveis >= 0 AND vagas_disponiveis <= vagas_total
  ),
  ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
  data_cadastro TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (id_centro, nome)
);

CREATE TABLE IF NOT EXISTS atendimentos (
  id_atendimento INTEGER PRIMARY KEY AUTOINCREMENT,
  id_usuario INTEGER NOT NULL REFERENCES usuarios(id_usuario),
  id_servico INTEGER NOT NULL REFERENCES servicos_acoes(id_servico),
  status TEXT NOT NULL DEFAULT 'Confirmado' CHECK (
    status IN ('Solicitado','Confirmado','Concluído','Cancelado')
  ),
  data_solicitacao TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  data_atualizacao TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_servicos_centro_categoria
  ON servicos_acoes(id_centro, categoria, ativo);
CREATE INDEX IF NOT EXISTS idx_atendimentos_usuario_historico
  ON atendimentos(id_usuario, data_solicitacao DESC);
CREATE UNIQUE INDEX IF NOT EXISTS uq_atendimento_ativo_usuario_servico
  ON atendimentos(id_usuario, id_servico)
  WHERE status IN ('Solicitado','Confirmado');

CREATE VIEW IF NOT EXISTS vw_acoes_com_vagas AS
  SELECT s.id_servico, s.nome AS servico, s.categoria, s.vagas_disponiveis,
         c.nome AS centro, c.bairro
  FROM servicos_acoes s
  JOIN centros_apoio c ON c.id_centro = s.id_centro
  WHERE s.ativo = 1 AND c.ativo = 1 AND s.vagas_disponiveis > 0;

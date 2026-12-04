PRAGMA foreign_keys = ON;

CREATE TABLE Usuario (
  id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  senha_hash TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK (perfil IN ('Cliente','Profissional','Admin')),
  data_cadastro TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE Cliente (
  id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  telefone TEXT
);
CREATE TABLE Profissional (
  id_profissional INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  especialidade TEXT
);
CREATE TABLE Servico (
  id_servico INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE
);
CREATE TABLE Componente (
  id_componente INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE,
  estoque INTEGER NOT NULL DEFAULT 0 CHECK (estoque >= 0)
);
CREATE TABLE Projeto (
  id_projeto INTEGER PRIMARY KEY AUTOINCREMENT,
  descricao TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Aberta' CHECK (status IN ('Aberta','Em andamento','Concluída')),
  prioridade TEXT NOT NULL DEFAULT 'Média' CHECK (prioridade IN ('Alta','Média','Baixa')),
  id_cliente INTEGER NOT NULL REFERENCES Cliente(id_cliente),
  id_servico INTEGER NOT NULL REFERENCES Servico(id_servico),
  id_profissional INTEGER NOT NULL REFERENCES Profissional(id_profissional),
  data_criacao TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE ProjetoComponente (
  id_projeto INTEGER NOT NULL REFERENCES Projeto(id_projeto) ON DELETE CASCADE,
  id_componente INTEGER NOT NULL REFERENCES Componente(id_componente),
  quantidade INTEGER NOT NULL DEFAULT 1 CHECK (quantidade > 0),
  PRIMARY KEY (id_projeto, id_componente)
);
CREATE TABLE StatusHistorico (
  id_historico INTEGER PRIMARY KEY AUTOINCREMENT,
  id_projeto INTEGER NOT NULL REFERENCES Projeto(id_projeto) ON DELETE CASCADE,
  status TEXT NOT NULL,
  data_hora TEXT DEFAULT CURRENT_TIMESTAMP,
  autor TEXT
);
CREATE TABLE Nota (
  id_nota INTEGER PRIMARY KEY AUTOINCREMENT,
  titulo TEXT NOT NULL,
  texto TEXT NOT NULL,
  autor TEXT,
  data_criacao TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_projeto_status ON Projeto(status);
CREATE VIEW vw_projetos_em_aberto AS
  SELECT p.id_projeto, p.descricao, c.nome AS cliente, s.nome AS servico, p.status
  FROM Projeto p
  JOIN Cliente c ON p.id_cliente = c.id_cliente
  JOIN Servico s ON p.id_servico = s.id_servico
  WHERE p.status <> 'Concluída';
CREATE TABLE schema_version (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE Componente ADD COLUMN preco REAL NOT NULL DEFAULT 0 CHECK (preco >= 0);
ALTER TABLE Componente ADD COLUMN estoque_minimo INTEGER NOT NULL DEFAULT 5 CHECK (estoque_minimo >= 0);
ALTER TABLE Projeto ADD COLUMN prazo DATE;
ALTER TABLE Projeto ADD COLUMN data_atualizacao TEXT;
UPDATE Projeto SET data_atualizacao = COALESCE(data_criacao, CURRENT_TIMESTAMP);

CREATE TABLE Usuario_novo (
  id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  senha_hash TEXT NOT NULL,
  perfil TEXT NOT NULL CHECK (perfil IN ('Cliente','Profissional','Admin')),
  data_cadastro TEXT DEFAULT CURRENT_TIMESTAMP,
  id_cliente INTEGER REFERENCES Cliente(id_cliente),
  id_profissional INTEGER REFERENCES Profissional(id_profissional)
);
INSERT INTO Usuario_novo (id_usuario,nome,email,senha_hash,perfil,data_cadastro)
  SELECT id_usuario,nome,email,senha_hash,perfil,data_cadastro FROM Usuario;
DROP TABLE Usuario;
ALTER TABLE Usuario_novo RENAME TO Usuario;

CREATE TABLE Avaliacao (
  id_avaliacao INTEGER PRIMARY KEY AUTOINCREMENT,
  id_projeto INTEGER NOT NULL UNIQUE REFERENCES Projeto(id_projeto) ON DELETE CASCADE,
  nota INTEGER NOT NULL CHECK (nota BETWEEN 1 AND 5),
  comentario TEXT,
  data TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER avaliacao_somente_concluido
BEFORE INSERT ON Avaliacao
WHEN (SELECT status FROM Projeto WHERE id_projeto = NEW.id_projeto) <> 'Concluída'
BEGIN
  SELECT RAISE(ABORT, 'A avaliação só pode ser registrada para projetos concluídos.');
END;

CREATE INDEX idx_projeto_cliente ON Projeto(id_cliente);
CREATE INDEX idx_projeto_profissional ON Projeto(id_profissional);
CREATE INDEX idx_projeto_servico ON Projeto(id_servico);
CREATE INDEX idx_status_historico_projeto ON StatusHistorico(id_projeto);

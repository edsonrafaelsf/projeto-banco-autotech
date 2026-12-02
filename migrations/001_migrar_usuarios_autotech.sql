-- SQLite: execute after schema.sql when the legacy Usuario table exists.
INSERT OR IGNORE INTO usuarios
  (id_usuario, nome, email, senha_hash, perfil, data_cadastro)
SELECT id_usuario, nome, email, senha_hash,
       CASE
         WHEN perfil IN ('Profissional', 'Admin') THEN 'Agente comunitário'
         ELSE 'Morador'
       END,
       data_cadastro
FROM Usuario;

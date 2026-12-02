INSERT INTO centros_apoio
  (nome, descricao, endereco, bairro, cidade, telefone, acessibilidade)
VALUES
  ('Casa Comum do Recife Antigo', 'Espaço demonstrativo de tecnologia, cultura e encontro comunitário.', 'Rua do Bom Jesus, 120', 'Recife Antigo', 'Recife', '(81) 3000-0001', 'Acesso no térreo; confirme recursos específicos'),
  ('Ponto de Encontro de Santo Amaro', 'Espaço demonstrativo de aprendizagem, cidadania e apoio de bairro.', 'Rua Frei Cassimiro, 85', 'Santo Amaro', 'Recife', '(81) 3000-0002', 'Rampa de acesso; confirme recursos específicos'),
  ('Casa das Aprendizagens da Várzea', 'Espaço demonstrativo para estudo, saberes locais e convivência.', 'Rua Azeredo Coutinho, 40', 'Várzea', 'Recife', '(81) 3000-0003', 'Acesso no térreo; confirme recursos específicos'),
  ('Rede de Apoio do Ibura', 'Espaço demonstrativo para orientação e ações de apoio mútuo.', 'Avenida Dois Rios, 300', 'Ibura', 'Recife', '(81) 3000-0004', 'Consulte o centro antes da visita'),
  ('Oficina Aberta do Alto José do Pinho', 'Espaço demonstrativo para criação maker, cultura e troca de saberes.', 'Rua da Harmonia, 25', 'Alto José do Pinho', 'Recife', '(81) 3000-0005', 'Consulte o centro antes da visita')
ON CONFLICT (nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Plantão de inclusão digital', 'Inclusão digital e maker',
       'Apoio para usar celular, e-mail, serviços digitais e navegar com segurança.',
       'Terças e quintas, manhã e tarde', 12, 8
FROM centros_apoio WHERE nome = 'Casa Comum do Recife Antigo'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Oficina maker de ideias do bairro', 'Inclusão digital e maker',
       'Experiências introdutórias com criação, prototipagem e tecnologia acessível.',
       'Sábados, manhã', 10, 6
FROM centros_apoio WHERE nome = 'Casa Comum do Recife Antigo'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Reforço escolar e preparação para o ENEM', 'Educação',
       'Encontros de estudo colaborativo em leitura, redação e matemática.',
       'Segundas e quartas, tarde', 16, 10
FROM centros_apoio WHERE nome = 'Ponto de Encontro de Santo Amaro'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Roda de cultura e saberes populares', 'Cultura e saberes',
       'Partilha de memórias, música e práticas culturais do território.',
       'Sextas, noite', 18, 12
FROM centros_apoio WHERE nome = 'Ponto de Encontro de Santo Amaro'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Apoio de leitura e matemática', 'Educação',
       'Acompanhamento em pequenos grupos para estudantes do ensino fundamental.',
       'Terças e quintas, tarde', 14, 9
FROM centros_apoio WHERE nome = 'Casa das Aprendizagens da Várzea'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Orientação e acolhimento comunitário', 'Acolhimento e cidadania',
       'Escuta inicial e orientação para encontrar serviços e direitos na rede local.',
       'Segundas a sextas, manhã', 10, 7
FROM centros_apoio WHERE nome = 'Rede de Apoio do Ibura'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Mutirão de apoio e convivência', 'Apoio comunitário',
       'Ação colaborativa de vizinhos com acolhida, convivência e apoio mútuo.',
       'Sábados, manhã', 20, 15
FROM centros_apoio WHERE nome = 'Rede de Apoio do Ibura'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO servicos_acoes
  (id_centro, nome, categoria, descricao, dias_horarios, vagas_total, vagas_disponiveis)
SELECT id_centro, 'Laboratório aberto de criação', 'Cultura e saberes',
       'Encontro maker para experimentar materiais, criação coletiva e saberes locais.',
       'Quartas, noite e sábados, tarde', 12, 5
FROM centros_apoio WHERE nome = 'Oficina Aberta do Alto José do Pinho'
ON CONFLICT (id_centro, nome) DO NOTHING;

INSERT INTO Cliente (nome, telefone) VALUES ('Maria Silva','(81) 99999-0001'),('João Pereira','(81) 99999-0002'),('Padaria Sol','(81) 3333-0003');
INSERT INTO Profissional (nome, especialidade) VALUES ('Edson','Automação e redes'),('Lucas Lima','Elétrica e iluminação');
INSERT INTO Servico (nome) VALUES ('Câmeras de segurança'),('Automação de iluminação'),('Controle de portão e acesso'),('Monitoramento de rede'),('Instalação elétrica'),('Manutenção de computadores'),('Reformas e pequenos reparos'),('Limpeza e conservação');
INSERT INTO Componente (nome, estoque) VALUES ('Câmera IP',6),('Módulo relé',6),('Sensor de presença',10),('Controlador ESP32',5),('Cabo de rede',20);
INSERT INTO Projeto (descricao,status,prioridade,id_cliente,id_servico,id_profissional,data_criacao) VALUES
 ('Instalar 4 câmeras na loja','Aberta','Alta',3,1,1,'2026-11-20 10:00:00'),
 ('Acender luzes por sensor de presença','Em andamento','Média',1,2,2,'2026-11-21 09:00:00'),
 ('Portão que abre pelo celular','Concluída','Baixa',2,3,1,'2026-11-15 08:00:00');
INSERT INTO ProjetoComponente VALUES (1,1,4),(2,3,2),(2,2,2),(3,4,1);
INSERT INTO StatusHistorico (id_projeto,status,data_hora,autor) VALUES
 (1,'Aberta','2026-11-20 10:00:00','Edson'),
 (2,'Aberta','2026-11-21 09:00:00','Lucas Lima'),(2,'Em andamento','2026-11-23 14:00:00','Lucas Lima'),
 (3,'Aberta','2026-11-15 08:00:00','Edson'),(3,'Em andamento','2026-11-17 11:00:00','Edson'),(3,'Concluída','2026-11-19 16:00:00','Edson');
INSERT INTO Nota (titulo,texto,autor) VALUES
 ('Padaria Sol','Cliente pediu [[Câmeras de segurança]]. Prefere contato por WhatsApp e prazo curto.','Edson'),
 ('Regra de estoque','Se o [[Sensor de presença]] ficar abaixo de 5 unidades, avisar o [[Edson]].','Edson'),
 ('Padrão de iluminação','Projetos de [[Automação de iluminação]] usam [[Sensor de presença]] e [[Módulo relé]].','Lucas Lima');

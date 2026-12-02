-- Ações, centros de apoio e disponibilidade atual.
SELECT s.id_servico, s.nome AS servico, s.categoria, c.nome AS centro,
       c.bairro, s.dias_horarios, s.vagas_disponiveis
FROM servicos_acoes s
JOIN centros_apoio c ON c.id_centro = s.id_centro
WHERE s.ativo = 1 AND c.ativo = 1 AND s.vagas_disponiveis > 0
ORDER BY c.bairro, s.categoria, s.nome;

-- Quantidade de ações e vagas abertas por categoria e bairro.
SELECT s.categoria, c.bairro, COUNT(*) AS total_acoes,
       SUM(s.vagas_disponiveis) AS total_vagas
FROM servicos_acoes s
JOIN centros_apoio c ON c.id_centro = s.id_centro
WHERE s.ativo = 1 AND c.ativo = 1
GROUP BY s.categoria, c.bairro
ORDER BY s.categoria, c.bairro;

-- Histórico de atendimentos de uma pessoa (substitua :id_usuario pelo ID).
SELECT a.id_atendimento, a.status, a.data_solicitacao, s.nome AS servico,
       c.nome AS centro, c.bairro
FROM atendimentos a
JOIN servicos_acoes s ON s.id_servico = a.id_servico
JOIN centros_apoio c ON c.id_centro = s.id_centro
WHERE a.id_usuario = :id_usuario
ORDER BY a.data_solicitacao DESC;

-- Reserva transacional: só decrementa quando ainda há vaga.
-- Execute dentro de uma transação e confirme apenas após inserir o atendimento.
UPDATE servicos_acoes
SET vagas_disponiveis = vagas_disponiveis - 1
WHERE id_servico = :id_servico AND vagas_disponiveis > 0;

-- O índice parcial uq_atendimento_ativo_usuario_servico impede duas
-- participações ativas do mesmo usuário na mesma ação.

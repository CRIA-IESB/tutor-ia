-- Libera o IP de cada pessoa do time no firewall do servidor da Azure.
-- Rode conectado ao banco master (não ao tutor_iesb), com o administrador
-- do servidor. No DBeaver: na conexão, troque o banco para master ou abra
-- uma conexão nova apontando para master.
--
-- Cada pessoa descobre o próprio IP público em https://ifconfig.me e manda
-- para quem administra. Se o IP mudar, rode de novo com o novo valor: a
-- regra com o mesmo nome é atualizada.
--
-- Funciona só na Azure (sp_set_firewall_rule não existe no SQL Server local).

EXECUTE sp_set_firewall_rule
    @name = N'gabriel_dev_back',
    @start_ip_address = '<IP_GABRIEL>',
    @end_ip_address = '<IP_GABRIEL>';

EXECUTE sp_set_firewall_rule
    @name = N'sofia_dev_front',
    @start_ip_address = '<IP_SOFIA>',
    @end_ip_address = '<IP_SOFIA>';

EXECUTE sp_set_firewall_rule
    @name = N'lara_pmo',
    @start_ip_address = '<IP_LARA>',
    @end_ip_address = '<IP_LARA>';

-- Para tirar a liberação de alguém:
-- EXECUTE sp_delete_firewall_rule @name = N'<nome>';

-- Conferência: regras em vigor (as do GitHub Actions somem sozinhas no fim
-- de cada execução)
SELECT name, start_ip_address, end_ip_address, modify_date
FROM sys.firewall_rules
ORDER BY name;

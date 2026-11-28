CREATE DATABASE IF NOT EXISTS monitoramento_processos
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE monitoramento_processos;

CREATE TABLE IF NOT EXISTS processos (
    id INT NOT NULL AUTO_INCREMENT,
    nome VARCHAR(150) NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    setor VARCHAR(120) NOT NULL,
    data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- Conferência da estrutura criada:
SHOW TABLES;
DESCRIBE processos;
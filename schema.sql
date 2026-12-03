CREATE DATABASE IF NOT EXISTS petshop_api
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE petshop_api;

CREATE TABLE IF NOT EXISTS tutores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    telefone VARCHAR(30) NOT NULL,
    cpf_cnpj VARCHAR(20) NULL,
    email VARCHAR(120) NULL,
    data_nascimento DATE NULL,
    rua VARCHAR(150) NULL,
    numero VARCHAR(20) NULL,
    bairro VARCHAR(100) NULL,
    cidade VARCHAR(100) NULL,
    estado VARCHAR(2) NULL,
    cep VARCHAR(15) NULL
);

CREATE TABLE IF NOT EXISTS pets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    especie VARCHAR(50) NOT NULL,
    tutor_id INT NOT NULL,
    CONSTRAINT fk_pets_tutor
        FOREIGN KEY (tutor_id) REFERENCES tutores(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);
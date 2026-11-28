import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

# Lê o .env localizado na pasta raiz do projeto.
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE)


def conectar():
    """Abre uma conexão MySQL ou gera um erro claro para o backend."""
    senha = os.getenv("DB_PASSWORD", "")

    try:
        conexao = mysql.connector.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=senha,
            database=os.getenv("DB_NAME", "monitoramento_processos"),
            connection_timeout=5,
            charset="utf8mb4",
            use_unicode=True
        )
        if not conexao.is_connected():
            conexao.close()
            raise RuntimeError("O MySQL não confirmou a conexão.")
        return conexao
    except (Error, ValueError) as erro:
        raise RuntimeError(f"Falha na conexão MySQL: {erro}") from erro

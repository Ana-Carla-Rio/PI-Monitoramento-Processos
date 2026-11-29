import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def conectar():
    try:
        conexao = mysql.connector.connect(
            host=os.getenv("DB_HOST", "db"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv(
                "DB_NAME",
                "monitoramento_processos"
            ),
            connection_timeout=10,
            charset="utf8mb4",
            use_unicode=True
        )

        if conexao.is_connected():
            return conexao

        conexao.close()
        return None

    except (Error, ValueError) as erro:
        print(f"Erro ao conectar ao MySQL: {erro}")
        return None

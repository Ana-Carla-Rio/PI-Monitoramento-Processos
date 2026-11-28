import logging
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from mysql.connector import Error

from database import conectar

app = Flask(__name__)
CORS(app)

app.logger.setLevel(logging.INFO)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def obter_conexao():
    """Retorna (conexao, erro_http)."""
    try:
        return conectar(), None
    except (Error, RuntimeError, ValueError) as erro:
        app.logger.exception("Falha ao conectar ao MySQL")
        return None, (
            jsonify({
                "erro": "Não foi possível conectar ao banco de dados.",
                "detalhe": str(erro)
            }),
            503
        )


@app.route("/", methods=["GET"])
def inicio():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/cadProcessos", methods=["GET"])
def tela_processos():
    return send_from_directory(FRONTEND_DIR, "cadProcessos.html")


@app.route("/api/health", methods=["GET"])
def health():
    conexao, erro_http = obter_conexao()
    if erro_http:
        return erro_http
    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT DATABASE(), VERSION()")
        banco, versao = cursor.fetchone()
        return jsonify({
            "status": "ok",
            "banco": banco,
            "mysql": versao
        }), 200
    except Error as erro:
        app.logger.exception("Falha no teste do banco")
        return jsonify({"erro": "Falha ao testar o banco.", "detalhe": str(erro)}), 500
    finally:
        try:
            cursor.close()
        except (UnboundLocalError, AttributeError):
            pass
        conexao.close()


@app.route("/api/processos", methods=["GET"])
def listar_processos():
    conexao, erro_http = obter_conexao()
    if erro_http:
        return erro_http

    cursor = None
    try:
        cursor = conexao.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, nome, tipo, setor, data_criacao
            FROM processos
            ORDER BY id DESC
        """)
        processos = cursor.fetchall()

        for processo in processos:
            if processo["data_criacao"]:
                processo["data_criacao"] = processo["data_criacao"].isoformat()

        return jsonify(processos), 200
    except Error as erro:
        app.logger.exception("Falha ao listar processos")
        return jsonify({"erro": "Não foi possível consultar os processos.",
                        "detalhe": str(erro)}), 500
    finally:
        if cursor:
            cursor.close()
        conexao.close()


@app.route("/api/processos", methods=["POST"])
def cadastrar_processo():
    dados = request.get_json(silent=True) or {}

    nome = dados.get("nome")
    tipo = dados.get("tipo")
    setor = dados.get("setor")

    if not all(isinstance(valor, str) and valor.strip()
               for valor in (nome, tipo, setor)):
        return jsonify({"erro": "Preencha todos os campos corretamente."}), 400

    nome, tipo, setor = nome.strip(), tipo.strip(), setor.strip()

    if len(nome) > 150 or len(tipo) > 50 or len(setor) > 120:
        return jsonify({"erro": "Um ou mais campos excedem o tamanho permitido."}), 400

    conexao, erro_http = obter_conexao()
    if erro_http:
        return erro_http

    cursor = None
    try:
        cursor = conexao.cursor()
        cursor.execute("""
            INSERT INTO processos (nome, tipo, setor)
            VALUES (%s, %s, %s)
        """, (nome, tipo, setor))
        conexao.commit()

        return jsonify({
            "mensagem": "Processo cadastrado com sucesso.",
            "processo": {
                "id": cursor.lastrowid,
                "nome": nome,
                "tipo": tipo,
                "setor": setor
            }
        }), 201
    except Error as erro:
        conexao.rollback()
        app.logger.exception("Falha ao cadastrar processo")
        return jsonify({"erro": "Não foi possível salvar o processo.",
                        "detalhe": str(erro)}), 500
    finally:
        if cursor:
            cursor.close()
        conexao.close()


@app.route("/api/processos/<int:processo_id>", methods=["PUT"])
def editar_processo(processo_id):
    dados = request.get_json(silent=True) or {}
    nome, tipo, setor = dados.get("nome"), dados.get("tipo"), dados.get("setor")

    if not all(isinstance(valor, str) and valor.strip()
               for valor in (nome, tipo, setor)):
        return jsonify({"erro": "Preencha todos os campos corretamente."}), 400

    nome, tipo, setor = nome.strip(), tipo.strip(), setor.strip()
    if len(nome) > 150 or len(tipo) > 50 or len(setor) > 120:
        return jsonify({"erro": "Um ou mais campos excedem o tamanho permitido."}), 400

    conexao, erro_http = obter_conexao()
    if erro_http:
        return erro_http

    cursor = None
    try:
        cursor = conexao.cursor()
        cursor.execute("""
            UPDATE processos
            SET nome = %s, tipo = %s, setor = %s
            WHERE id = %s
        """, (nome, tipo, setor, processo_id))

        if cursor.rowcount == 0:
            cursor.execute("SELECT id FROM processos WHERE id = %s", (processo_id,))
            if cursor.fetchone() is None:
                return jsonify({"erro": "Processo não encontrado."}), 404

        conexao.commit()
        return jsonify({"mensagem": "Processo atualizado com sucesso."}), 200
    except Error as erro:
        conexao.rollback()
        app.logger.exception("Falha ao editar processo")
        return jsonify({"erro": "Não foi possível atualizar o processo.",
                        "detalhe": str(erro)}), 500
    finally:
        if cursor:
            cursor.close()
        conexao.close()


@app.route("/api/processos/<int:processo_id>", methods=["DELETE"])
def excluir_processo(processo_id):
    conexao, erro_http = obter_conexao()
    if erro_http:
        return erro_http

    cursor = None
    try:
        cursor = conexao.cursor()
        cursor.execute("DELETE FROM processos WHERE id = %s", (processo_id,))

        if cursor.rowcount == 0:
            return jsonify({"erro": "Processo não encontrado."}), 404

        conexao.commit()
        return jsonify({"mensagem": "Processo excluído com sucesso."}), 200
    except Error as erro:
        conexao.rollback()
        app.logger.exception("Falha ao excluir processo")
        return jsonify({"erro": "Não foi possível excluir o processo.",
                        "detalhe": str(erro)}), 500
    finally:
        if cursor:
            cursor.close()
        conexao.close()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

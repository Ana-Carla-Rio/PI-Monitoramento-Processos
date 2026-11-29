import logging
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from database import conectar

app = Flask(__name__)
CORS(app)
app.logger.setLevel(logging.INFO)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

PROCESSOS_INICIAIS = [
    (
        "Análise de Solicitação de Compras",
        "Administrativo",
        "Compras"
    ),
    (
        "Controle de Pagamento de Fornecedores",
        "Financeiro",
        "Financeiro"
    ),
    (
        "Gestão de Solicitações de Manutenção",
        "Operacional",
        "Manutenção"
    ),
]


def cadastrar_processos_iniciais():
    """Insere somente os exemplos que ainda não existem."""

    conexao = None
    cursor = None

    # Aguarda o MySQL ficar disponível.
    for tentativa in range(12):
        conexao = conectar()

        if conexao:
            break

        app.logger.info(
            "Aguardando MySQL... tentativa %s/12",
            tentativa + 1
        )
        time.sleep(5)

    if conexao is None:
        app.logger.error(
            "Não foi possível conectar ao MySQL."
        )
        return

    try:
        cursor = conexao.cursor()
        inseridos = 0

        for nome, tipo, setor in PROCESSOS_INICIAIS:

            cursor.execute(
                """
                SELECT id
                FROM processos
                WHERE nome = %s
                LIMIT 1
                """,
                (nome,)
            )

            if cursor.fetchone() is None:

                cursor.execute(
                    """
                    INSERT INTO processos
                    (nome, tipo, setor)
                    VALUES (%s, %s, %s)
                    """,
                    (nome, tipo, setor)
                )

                inseridos += 1

        conexao.commit()

        app.logger.info(
            "Verificação dos exemplos concluída. "
            "Novos registros: %s",
            inseridos
        )

    except Exception:
        conexao.rollback()
        app.logger.exception(
            "Erro ao cadastrar processos iniciais."
        )

    finally:
        if cursor:
            cursor.close()

        conexao.close()


@app.route("/", methods=["GET"])
def inicio():
    return send_from_directory(
        FRONTEND_DIR,
        "index.html"
    )


@app.route("/cadProcessos", methods=["GET"])
def tela_processos():
    return send_from_directory(
        FRONTEND_DIR,
        "cadProcessos.html"
    )


@app.route("/api/health", methods=["GET"])
def health():

    conexao = conectar()

    if conexao is None:
        return jsonify({
            "status": "erro",
            "mensagem": "Banco indisponível"
        }), 503

    cursor = None

    try:
        cursor = conexao.cursor()
        cursor.execute(
            "SELECT DATABASE(), VERSION()"
        )

        banco, versao = cursor.fetchone()

        return jsonify({
            "status": "ok",
            "banco": banco,
            "mysql": versao
        }), 200

    except Exception as erro:
        app.logger.exception(
            "Falha no teste do banco"
        )

        return jsonify({
            "status": "erro",
            "detalhe": str(erro)
        }), 500

    finally:
        if cursor:
            cursor.close()

        conexao.close()


@app.route("/api/processos", methods=["GET"])
def listar_processos():

    conexao = conectar()

    if conexao is None:
        return jsonify({
            "erro": "Não foi possível conectar ao banco de dados"
        }), 503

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
                processo["data_criacao"] = (
                    processo["data_criacao"].isoformat()
                )

        return jsonify(processos), 200

    except Exception as erro:
        app.logger.exception(
            "Falha ao listar processos"
        )

        return jsonify({
            "erro": "Não foi possível consultar os processos",
            "detalhe": str(erro)
        }), 500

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

    if not all(
        isinstance(valor, str) and valor.strip()
        for valor in (nome, tipo, setor)
    ):
        return jsonify({
            "erro": "Preencha todos os campos corretamente"
        }), 400

    nome = nome.strip()
    tipo = tipo.strip()
    setor = setor.strip()

    if (
        len(nome) > 150
        or len(tipo) > 50
        or len(setor) > 120
    ):
        return jsonify({
            "erro": "Um ou mais campos excedem o tamanho permitido"
        }), 400

    conexao = conectar()

    if conexao is None:
        return jsonify({
            "erro": "Não foi possível conectar ao banco de dados"
        }), 503

    cursor = None

    try:
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO processos (nome, tipo, setor)
            VALUES (%s, %s, %s)
            """,
            (nome, tipo, setor)
        )

        conexao.commit()

        return jsonify({
            "mensagem": "Processo cadastrado com sucesso",
            "processo": {
                "id": cursor.lastrowid,
                "nome": nome,
                "tipo": tipo,
                "setor": setor
            }
        }), 201

    except Exception as erro:
        conexao.rollback()

        app.logger.exception(
            "Falha ao cadastrar processo"
        )

        return jsonify({
            "erro": "Não foi possível salvar o processo",
            "detalhe": str(erro)
        }), 500

    finally:
        if cursor:
            cursor.close()

        conexao.close()


@app.route(
    "/api/processos/<int:processo_id>",
    methods=["PUT"]
)
def editar_processo(processo_id):

    dados = request.get_json(silent=True) or {}

    nome = dados.get("nome")
    tipo = dados.get("tipo")
    setor = dados.get("setor")

    if not all(
        isinstance(valor, str) and valor.strip()
        for valor in (nome, tipo, setor)
    ):
        return jsonify({
            "erro": "Preencha todos os campos corretamente"
        }), 400

    nome = nome.strip()
    tipo = tipo.strip()
    setor = setor.strip()

    if (
        len(nome) > 150
        or len(tipo) > 50
        or len(setor) > 120
    ):
        return jsonify({
            "erro": "Um ou mais campos excedem o tamanho permitido"
        }), 400

    conexao = conectar()

    if conexao is None:
        return jsonify({
            "erro": "Não foi possível conectar ao banco de dados"
        }), 503

    cursor = None

    try:
        cursor = conexao.cursor()

        cursor.execute(
            """
            UPDATE processos
            SET nome = %s,
                tipo = %s,
                setor = %s
            WHERE id = %s
            """,
            (nome, tipo, setor, processo_id)
        )

        if cursor.rowcount == 0:

            cursor.execute(
                "SELECT id FROM processos WHERE id = %s",
                (processo_id,)
            )

            if cursor.fetchone() is None:
                return jsonify({
                    "erro": "Processo não encontrado"
                }), 404

        conexao.commit()

        return jsonify({
            "mensagem": "Processo atualizado com sucesso"
        }), 200

    except Exception as erro:
        conexao.rollback()

        app.logger.exception(
            "Falha ao editar processo"
        )

        return jsonify({
            "erro": "Não foi possível atualizar o processo",
            "detalhe": str(erro)
        }), 500

    finally:
        if cursor:
            cursor.close()

        conexao.close()


@app.route(
    "/api/processos/<int:processo_id>",
    methods=["DELETE"]
)
def excluir_processo(processo_id):

    conexao = conectar()

    if conexao is None:
        return jsonify({
            "erro": "Não foi possível conectar ao banco de dados"
        }), 503

    cursor = None

    try:
        cursor = conexao.cursor()

        cursor.execute(
            "DELETE FROM processos WHERE id = %s",
            (processo_id,)
        )

        if cursor.rowcount == 0:
            return jsonify({
                "erro": "Processo não encontrado"
            }), 404

        conexao.commit()

        return jsonify({
            "mensagem": "Processo excluído com sucesso"
        }), 200

    except Exception as erro:
        conexao.rollback()

        app.logger.exception(
            "Falha ao excluir processo"
        )

        return jsonify({
            "erro": "Não foi possível excluir o processo",
            "detalhe": str(erro)
        }), 500

    finally:
        if cursor:
            cursor.close()

        conexao.close()


if __name__ == "__main__":

    cadastrar_processos_iniciais()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )

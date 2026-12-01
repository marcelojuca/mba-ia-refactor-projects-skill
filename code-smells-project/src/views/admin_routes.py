from flask import Blueprint, jsonify, request

from src.models.usuario_model import TIPO_ADMIN


def build_admin_routes(controller, require_role):
    bp = Blueprint("admin", __name__)

    @bp.post("/admin/reset-db")
    @require_role(TIPO_ADMIN)
    def reset_database():
        controller.resetar_banco()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    @bp.post("/admin/query")
    @require_role(TIPO_ADMIN)
    def executar_query():
        dados = controller.executar_consulta(request.get_json(silent=True))
        return jsonify({"dados": dados, "sucesso": True}), 200

    return bp

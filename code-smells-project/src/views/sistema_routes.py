from flask import Blueprint, jsonify


def build_sistema_routes(controller):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify(controller.indice())

    @bp.get("/health")
    def health_check():
        return jsonify(controller.health()), 200

    return bp

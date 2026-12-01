from flask import Flask
from flask_cors import CORS

from src.config.settings import load_settings
from src.controllers.admin_controller import AdminController
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.auth import build_guards
from src.middlewares.error_handler import register_error_handlers
from src.models.admin_model import AdminModel
from src.models.database import Database
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.relatorio_model import RelatorioModel
from src.models.usuario_model import UsuarioModel
from src.services.notification_service import NotificationService
from src.services.password_hasher import PasswordHasher
from src.services.token_service import TokenService
from src.views.admin_routes import build_admin_routes
from src.views.pedido_routes import build_pedido_routes
from src.views.produto_routes import build_produto_routes
from src.views.relatorio_routes import build_relatorio_routes
from src.views.sistema_routes import build_sistema_routes
from src.views.usuario_routes import build_usuario_routes


def create_app(settings=None):
    """Composition root: config -> DB -> models -> services -> controllers -> routes."""
    settings = settings or load_settings()
    app = Flask(__name__)
    app.config.update(SECRET_KEY=settings.secret_key, DEBUG=settings.debug)
    CORS(app, origins=settings.cors_origins)

    hasher = PasswordHasher()
    db = Database(settings.database_path)
    db.init_app(app)
    db.init_schema(hasher.hash)

    produtos = ProdutoModel(db)
    usuarios = UsuarioModel(db)
    pedidos = PedidoModel(db)
    relatorios = RelatorioModel(db)

    tokens = TokenService(settings.secret_key, settings.token_max_age)
    usuario_controller = UsuarioController(usuarios, hasher, tokens)
    _, require_role = build_guards(usuario_controller.usuario_do_token)

    app.register_blueprint(build_sistema_routes(SistemaController(relatorios, settings.ambiente)))
    app.register_blueprint(build_produto_routes(ProdutoController(produtos)))
    app.register_blueprint(build_usuario_routes(usuario_controller))
    app.register_blueprint(build_pedido_routes(
        PedidoController(pedidos, produtos, usuarios, NotificationService())
    ))
    app.register_blueprint(build_relatorio_routes(RelatorioController(relatorios)))
    app.register_blueprint(build_admin_routes(AdminController(AdminModel(db)), require_role))
    register_error_handlers(app)
    return app

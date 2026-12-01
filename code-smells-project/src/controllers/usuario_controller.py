import logging

from src.controllers.errors import NotFoundError, UnauthorizedError, ValidationError
from src.models.usuario_model import TIPO_CLIENTE, usuario_publico

logger = logging.getLogger(__name__)

CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


def _texto(dados, campo):
    valor = dados.get(campo, "")
    return valor if isinstance(valor, str) else ""


class UsuarioController:
    def __init__(self, usuarios, hasher, tokens):
        self.usuarios = usuarios
        self.hasher = hasher
        self.tokens = tokens

    def listar(self):
        return self.usuarios.listar()

    def obter(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario_publico(usuario)

    def criar(self, dados):
        if not dados or not isinstance(dados, dict):
            raise ValidationError("Dados inválidos")
        nome, email, senha = _texto(dados, "nome"), _texto(dados, "email"), _texto(dados, "senha")
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        # `tipo` is never taken from the body: public sign-up always creates a client account.
        usuario_id = self.usuarios.criar(nome, email, self.hasher.hash(senha), TIPO_CLIENTE)
        logger.info("Usuário criado id=%s", usuario_id)
        return usuario_id

    def autenticar(self, dados):
        dados = dados if isinstance(dados, dict) else {}
        email, senha = _texto(dados, "email"), _texto(dados, "senha")
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        usuario = self.usuarios.buscar_por_email(email)
        ok, precisa_upgrade = self.hasher.verificar(usuario["senha"], senha) if usuario else (False, False)
        if not ok:
            logger.info("Login falhou")
            raise UnauthorizedError("Email ou senha inválidos")
        if precisa_upgrade:
            self.usuarios.atualizar_senha_hash(usuario["id"], self.hasher.hash(senha))
        logger.info("Login bem-sucedido usuario_id=%s", usuario["id"])
        return usuario_publico(usuario, CAMPOS_LOGIN), self.tokens.emitir(usuario["id"])

    def usuario_do_token(self, token):
        """Resolves a Bearer token to the user row (or None). Used by the auth middleware."""
        usuario_id = self.tokens.verificar(token) if token else None
        return self.usuarios.buscar_por_id(usuario_id) if usuario_id is not None else None

import logging

from src.controllers.errors import NotFoundError, ValidationError
from src.controllers.validators import is_int, require_body
from src.models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO, STATUS_VALIDOS, EstoqueInsuficiente

logger = logging.getLogger(__name__)


def validar_itens(itens):
    if not isinstance(itens, list) or not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    for item in itens:
        if not isinstance(item, dict) or not is_int(item.get("produto_id")):
            raise ValidationError("Cada item deve ter produto_id inteiro")
        if not is_int(item.get("quantidade")) or item["quantidade"] <= 0:
            raise ValidationError("Quantidade deve ser um inteiro maior que zero")
    return itens


class PedidoController:
    def __init__(self, pedidos, produtos, usuarios, notificacoes):
        self.pedidos = pedidos
        self.produtos = produtos
        self.usuarios = usuarios
        self.notificacoes = notificacoes

    def criar(self, dados):
        require_body(dados)
        usuario_id = dados.get("usuario_id")
        if not usuario_id:
            raise ValidationError("Usuario ID é obrigatório")
        itens = validar_itens(dados.get("itens", []))
        if not is_int(usuario_id) or not self.usuarios.existe(usuario_id):
            raise ValidationError("Usuário não encontrado")

        catalogo = self.produtos.buscar_ativos_por_ids({item["produto_id"] for item in itens})
        total, linhas = 0, []
        for item in itens:
            produto = catalogo.get(item["produto_id"])
            if produto is None:
                raise ValidationError(f"Produto {item['produto_id']} não encontrado")
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
            total += produto["preco"] * item["quantidade"]
            linhas.append({**item, "preco_unitario": produto["preco"]})

        try:
            pedido_id = self.pedidos.criar(usuario_id, linhas, total)
        except EstoqueInsuficiente as exc:
            raise ValidationError(f"Estoque insuficiente para {catalogo[exc.produto_id]['nome']}") from None

        self.notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar_todos(self):
        return self.pedidos.listar()

    def listar_por_usuario(self, usuario_id):
        return self.pedidos.listar(usuario_id=usuario_id)

    def atualizar_status(self, pedido_id, dados):
        dados = dados if isinstance(dados, dict) else {}
        novo_status = dados.get("status", "")
        if novo_status not in STATUS_VALIDOS:
            raise ValidationError("Status inválido")
        if self.pedidos.atualizar_status(pedido_id, novo_status) == 0:
            raise NotFoundError("Pedido não encontrado")
        if novo_status == STATUS_APROVADO:
            self.notificacoes.pedido_aprovado(pedido_id)
        elif novo_status == STATUS_CANCELADO:
            self.notificacoes.pedido_cancelado(pedido_id)

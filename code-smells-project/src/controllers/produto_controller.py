import logging

from src.controllers.errors import NotFoundError, ValidationError
from src.controllers.validators import (
    non_negative_number,
    optional_float,
    optional_string,
    require_body,
    require_fields,
)
from src.models.produto_model import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS

logger = logging.getLogger(__name__)

NOME_MIN = 2
NOME_MAX = 200
CAMPOS_OBRIGATORIOS = (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque"))
MSG_NAO_ENCONTRADO = "Produto não encontrado"


def validar_produto(dados):
    """Single product validator used by create and update."""
    require_body(dados)
    require_fields(dados, CAMPOS_OBRIGATORIOS)
    nome = dados["nome"]
    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    preco = non_negative_number(dados["preco"], "Preço")
    estoque = non_negative_number(dados["estoque"], "Estoque")
    if len(nome) < NOME_MIN:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_MAX:
        raise ValidationError("Nome muito longo")
    categoria = optional_string(dados, "categoria", CATEGORIA_PADRAO)
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(list(CATEGORIAS_VALIDAS)))
    return {
        "nome": nome,
        "descricao": optional_string(dados, "descricao", ""),
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    def listar(self):
        return self.produtos.listar_ativos()

    def obter(self, produto_id):
        produto = self.produtos.buscar_ativo(produto_id)
        if produto is None:
            raise NotFoundError(MSG_NAO_ENCONTRADO)
        return produto

    def pesquisar(self, termo, categoria, preco_min, preco_max):
        return self.produtos.pesquisar(
            termo=termo,
            categoria=categoria,
            preco_min=optional_float(preco_min, "preco_min"),
            preco_max=optional_float(preco_max, "preco_max"),
        )

    def criar(self, dados):
        produto_id = self.produtos.criar(**validar_produto(dados))
        logger.info("Produto criado id=%s", produto_id)
        return produto_id

    def atualizar(self, produto_id, dados):
        self.obter(produto_id)
        if self.produtos.atualizar(produto_id, **validar_produto(dados)) == 0:
            raise NotFoundError(MSG_NAO_ENCONTRADO)

    def deletar(self, produto_id):
        if self.produtos.desativar(produto_id) == 0:
            raise NotFoundError(MSG_NAO_ENCONTRADO)
        logger.info("Produto desativado id=%s", produto_id)

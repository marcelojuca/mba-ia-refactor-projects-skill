from collections import defaultdict

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO)


class EstoqueInsuficiente(Exception):
    def __init__(self, produto_id):
        super().__init__(produto_id)
        self.produto_id = produto_id


class PedidoModel:
    def __init__(self, db):
        self.db = db

    def criar(self, usuario_id, itens, total):
        """Creates the order, its items and the stock decrement in ONE transaction.

        `itens` = [{"produto_id", "quantidade", "preco_unitario"}]. Raises EstoqueInsuficiente
        (and rolls everything back) when a conditional decrement does not match a row.
        """
        conn = self.db.connection()
        with conn:
            pedido_id = conn.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, STATUS_PENDENTE, total),
            ).lastrowid
            for item in itens:
                conn.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"]),
                )
                atualizados = conn.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND ativo = 1 AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                ).rowcount
                if atualizados == 0:
                    raise EstoqueInsuficiente(item["produto_id"])
        return pedido_id

    def listar(self, usuario_id=None):
        """History read: 2 queries total; items join the product regardless of `ativo`."""
        conn = self.db.connection()
        filtro, params = ("WHERE usuario_id = ?", (usuario_id,)) if usuario_id is not None else ("", ())
        pedidos = conn.execute(f"SELECT * FROM pedidos {filtro} ORDER BY id", params).fetchall()
        itens = conn.execute(
            "SELECT ip.pedido_id, ip.produto_id, p.nome AS produto_nome, ip.quantidade, ip.preco_unitario "
            "FROM itens_pedido ip JOIN produtos p ON p.id = ip.produto_id "
            f"WHERE ip.pedido_id IN (SELECT id FROM pedidos {filtro}) ORDER BY ip.id",
            params,
        ).fetchall()
        itens_por_pedido = defaultdict(list)
        for item in itens:
            itens_por_pedido[item["pedido_id"]].append({
                "produto_id": item["produto_id"],
                "produto_nome": item["produto_nome"],
                "quantidade": item["quantidade"],
                "preco_unitario": item["preco_unitario"],
            })
        return [
            {
                "id": pedido["id"],
                "usuario_id": pedido["usuario_id"],
                "status": pedido["status"],
                "total": pedido["total"],
                "criado_em": pedido["criado_em"],
                "itens": itens_por_pedido[pedido["id"]],
            }
            for pedido in pedidos
        ]

    def atualizar_status(self, pedido_id, status):
        conn = self.db.connection()
        with conn:
            return conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)).rowcount

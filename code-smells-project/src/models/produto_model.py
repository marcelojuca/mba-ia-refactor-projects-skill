CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"


class ProdutoModel:
    """Catalog reads and writes. Soft-deleted rows (ativo = 0) are invisible to the catalog."""

    def __init__(self, db):
        self.db = db

    def listar_ativos(self):
        rows = self.db.connection().execute("SELECT * FROM produtos WHERE ativo = 1 ORDER BY id").fetchall()
        return [dict(row) for row in rows]

    def buscar_ativo(self, produto_id):
        row = self.db.connection().execute(
            "SELECT * FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
        ).fetchone()
        return dict(row) if row else None

    def buscar_ativos_por_ids(self, produto_ids):
        if not produto_ids:
            return {}
        placeholders = ", ".join("?" for _ in produto_ids)
        rows = self.db.connection().execute(
            f"SELECT * FROM produtos WHERE ativo = 1 AND id IN ({placeholders})", list(produto_ids)
        ).fetchall()
        return {row["id"]: dict(row) for row in rows}

    def pesquisar(self, termo=None, categoria=None, preco_min=None, preco_max=None):
        clauses, params = ["ativo = 1"], []
        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min is not None:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max is not None:
            clauses.append("preco <= ?")
            params.append(preco_max)
        sql = f"SELECT * FROM produtos WHERE {' AND '.join(clauses)} ORDER BY id"  # only placeholders interpolated
        return [dict(row) for row in self.db.connection().execute(sql, params).fetchall()]

    def criar(self, nome, descricao, preco, estoque, categoria):
        conn = self.db.connection()
        with conn:
            return conn.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            ).lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        conn = self.db.connection()
        with conn:
            return conn.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? "
                "WHERE id = ? AND ativo = 1",
                (nome, descricao, preco, estoque, categoria, produto_id),
            ).rowcount

    def desativar(self, produto_id):
        """Soft delete: order history keeps referencing the row. Returns 0 if unknown/already deleted."""
        conn = self.db.connection()
        with conn:
            return conn.execute(
                "UPDATE produtos SET ativo = 0 WHERE id = ? AND ativo = 1", (produto_id,)
            ).rowcount

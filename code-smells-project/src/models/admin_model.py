import sqlite3


class ConsultaInvalida(Exception):
    pass


class AdminModel:
    def __init__(self, db):
        self.db = db

    def resetar(self):
        """Wipes every table in one transaction (children first)."""
        conn = self.db.connection()
        with conn:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                conn.execute(f"DELETE FROM {tabela}")  # fixed table names, no user input

    def consultar_somente_leitura(self, sql):
        """Runs a single SELECT on a read-only connection (mode=ro + query_only)."""
        conn = self.db.connect_readonly()
        try:
            return [dict(row) for row in conn.execute(sql).fetchall()]
        except sqlite3.Error as exc:
            raise ConsultaInvalida(str(exc)) from exc
        finally:
            conn.close()

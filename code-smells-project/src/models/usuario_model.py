TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")


def usuario_publico(row, campos=CAMPOS_PUBLICOS):
    """Serializer that never exposes the password hash."""
    return {campo: row[campo] for campo in campos}


class UsuarioModel:
    def __init__(self, db):
        self.db = db

    def listar(self):
        rows = self.db.connection().execute("SELECT * FROM usuarios ORDER BY id").fetchall()
        return [usuario_publico(row) for row in rows]

    def buscar_por_id(self, usuario_id):
        row = self.db.connection().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return dict(row) if row else None

    def buscar_por_email(self, email):
        row = self.db.connection().execute(
            "SELECT * FROM usuarios WHERE email = ? ORDER BY id LIMIT 1", (email,)
        ).fetchone()
        return dict(row) if row else None

    def existe(self, usuario_id):
        return self.db.connection().execute(
            "SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone() is not None

    def criar(self, nome, email, senha_hash, tipo=TIPO_CLIENTE):
        conn = self.db.connection()
        with conn:
            return conn.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            ).lastrowid

    def atualizar_senha_hash(self, usuario_id, senha_hash):
        conn = self.db.connection()
        with conn:
            conn.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (senha_hash, usuario_id))

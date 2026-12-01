import hmac

from werkzeug.security import check_password_hash, generate_password_hash

_HASH_PREFIXES = ("scrypt:", "pbkdf2:")


class PasswordHasher:
    def hash(self, senha):
        return generate_password_hash(senha)

    def verificar(self, armazenada, senha):
        """Returns (ok, precisa_upgrade). Legacy plaintext rows are accepted once and flagged for re-hash."""
        if not armazenada:
            return False, False
        if armazenada.startswith(_HASH_PREFIXES):
            return check_password_hash(armazenada, senha), False
        ok = hmac.compare_digest(armazenada.encode(), senha.encode())
        return ok, ok

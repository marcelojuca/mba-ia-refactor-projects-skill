from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer


class TokenService:
    """Signed, expiring login tokens (itsdangerous ships with Flask)."""

    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth")
        self._max_age = max_age

    def emitir(self, usuario_id):
        return self._serializer.dumps({"uid": usuario_id})

    def verificar(self, token):
        try:
            return self._serializer.loads(token, max_age=self._max_age)["uid"]
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            return None

from functools import wraps

from flask import g, request

from src.controllers.errors import ForbiddenError, UnauthorizedError


def build_guards(resolver_usuario):
    """`resolver_usuario(token) -> user row | None` is injected by the composition root."""

    def usuario_atual():
        header = request.headers.get("Authorization", "")
        token = header[7:].strip() if header.startswith("Bearer ") else None
        return resolver_usuario(token)

    def require_auth(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            g.usuario_atual = usuario_atual()
            if g.usuario_atual is None:
                raise UnauthorizedError("Autenticação necessária")
            return view(*args, **kwargs)
        return wrapper

    def require_role(*tipos):
        def decorator(view):
            @wraps(view)
            @require_auth
            def wrapper(*args, **kwargs):
                if g.usuario_atual["tipo"] not in tipos:
                    raise ForbiddenError("Acesso negado")
                return view(*args, **kwargs)
            return wrapper
        return decorator

    return require_auth, require_role

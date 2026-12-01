from src.controllers.errors import ValidationError


def require_body(dados, mensagem="Dados inválidos"):
    if not dados or not isinstance(dados, dict):
        raise ValidationError(mensagem)
    return dados


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def require_fields(dados, campos):
    """campos = [(nome_do_campo, rótulo)]; raises '<rótulo> é obrigatório' for the first missing one."""
    for campo, rotulo in campos:
        if campo not in dados or dados[campo] is None:
            raise ValidationError(f"{rotulo} é obrigatório")


def non_negative_number(valor, rotulo):
    if not is_number(valor):
        raise ValidationError(f"{rotulo} deve ser numérico")
    if valor < 0:
        raise ValidationError(f"{rotulo} não pode ser negativo")
    return valor


def optional_float(valor, campo):
    if valor in (None, ""):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        raise ValidationError(f"{campo} deve ser numérico") from None


def optional_string(dados, campo, default=""):
    valor = dados.get(campo, default)
    if valor is None:
        return default
    if not isinstance(valor, str):
        raise ValidationError(f"{campo} deve ser texto")
    return valor

import logging
import re

from src.controllers.errors import ValidationError
from src.models.admin_model import ConsultaInvalida

logger = logging.getLogger(__name__)

_SELECT = re.compile(r"^\s*select\b", re.IGNORECASE)


class AdminController:
    def __init__(self, admin):
        self.admin = admin

    def resetar_banco(self):
        self.admin.resetar()
        logger.warning("Banco de dados resetado")

    def executar_consulta(self, dados):
        dados = dados if isinstance(dados, dict) else {}
        sql = dados.get("sql", "")
        if not sql or not isinstance(sql, str):
            raise ValidationError("Query não informada")
        sql = sql.strip().rstrip(";").strip()
        if ";" in sql or not _SELECT.match(sql):
            raise ValidationError("Apenas um único SELECT somente-leitura é permitido")
        try:
            return self.admin.consultar_somente_leitura(sql)
        except ConsultaInvalida as exc:
            logger.warning("Consulta administrativa inválida: %s", exc)
            raise ValidationError("Query inválida") from None

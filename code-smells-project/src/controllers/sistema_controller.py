VERSAO_API = "1.0.0"

ENDPOINTS = {
    "produtos": "/produtos",
    "usuarios": "/usuarios",
    "pedidos": "/pedidos",
    "login": "/login",
    "relatorios": "/relatorios/vendas",
    "health": "/health",
}


class SistemaController:
    def __init__(self, relatorios, ambiente):
        self.relatorios = relatorios
        self.ambiente = ambiente

    def indice(self):
        return {"mensagem": "Bem-vindo à API da Loja", "versao": VERSAO_API, "endpoints": ENDPOINTS}

    def health(self):
        return {
            "status": "ok",
            "database": "connected",
            "counts": self.relatorios.contagens(),
            "versao": VERSAO_API,
            "ambiente": self.ambiente,
        }

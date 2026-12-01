# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=<token-admin> PAYMENT_GATEWAY_KEY=<chave> npm start
```

A aplicação sobe em `http://localhost:3000` (ou na porta de `PORT`). O banco SQLite é em memória e já carrega seeds automaticamente no boot.

As variáveis de ambiente estão documentadas em `.env.example`. Os endpoints administrativos (`GET /api/admin/financial-report` e `DELETE /api/users/:id`) exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`; sem `ADMIN_TOKEN` configurado eles respondem 403.

## Estrutura

```
src/
├── app.js            # composition root (createApp) + bootstrap
├── config/           # leitura de variáveis de ambiente
├── models/           # conexão, schema, seed e repositórios (SQL parametrizado)
├── controllers/      # casos de uso, validação e erros de domínio
├── routes/           # rotas Express (camada HTTP)
├── views/            # serialização das respostas
├── services/         # gateway de pagamento, hash de senha, logger
└── middlewares/      # autenticação admin, tratamento de erros, async handler
```

Exemplos de requisições estão em `api.http`.

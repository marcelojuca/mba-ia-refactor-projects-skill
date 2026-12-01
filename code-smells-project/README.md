# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

Configuração por variáveis de ambiente (veja `.env.example`): `SECRET_KEY`, `FLASK_DEBUG` (padrão desligado), `HOST` (padrão `127.0.0.1`; use `0.0.0.0` para expor), `PORT`, `DATABASE_PATH`, `TOKEN_MAX_AGE`, `CORS_ORIGINS`, `APP_ENV`.

Os endpoints `/admin/*` exigem um usuário `admin`: faça `POST /login` e envie o `token` retornado em `Authorization: Bearer <token>`.

# Validação pós-refatoração — Projeto 1 (code-smells-project)

Gerado com um smoke test HTTP independente (fora da skill), na 2ª execução da skill (após o feedback sobre o AP-10): a mesma lista de requisições foi enviada à aplicação **original** (commit `6d1ce62`) e à **refatorada**, cada uma sobre um banco recém-criado.

## Boot da aplicação refatorada

```
$ python app.py
2026-12-01 10:06:59,558 WARNING src.config.settings: SECRET_KEY not set; using a random ephemeral key (tokens expire on restart)
2026-12-01 10:06:59,786 INFO __main__: Servidor iniciado em http://127.0.0.1:5098
 * Serving Flask app 'src.app'
 * Debug mode: off
2026-12-01 10:06:59,791 INFO werkzeug: [31m[1mWARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.[0m
 * Running on http://127.0.0.1:5098
```

## Comparação antes × depois

| # | Request | Antes | Depois | Resultado |
|---|---|---|---|---|
| 1 | `GET /` — index | 200 | 200 | ✅ igual |
| 2 | `GET /health` — health | 200 | 200 | 🔒 status igual; não expõe mais `secret_key`, `db_path`, `debug` |
| 3 | `GET /produtos` — listar produtos | 200 | 200 | ✅ igual |
| 4 | `GET /produtos/1` — produto 1 | 200 | 200 | ✅ igual |
| 5 | `GET /produtos/999` — produto 999 | 404 | 404 | ✅ igual |
| 6 | `GET /produtos/busca?q=Note` — busca termo | 200 | 200 | ✅ igual |
| 7 | `GET /produtos/busca?categoria=informatica&preco_min=100&preco_max=6000` — busca filtros | 200 | 200 | ✅ igual |
| 8 | `GET /produtos/busca?q=%27)%20OR%201%3D1%20--` — busca sqli | 200 | 200 | ✅ igual |
| 9 | `POST /produtos` — criar produto | 201 | 201 | ✅ igual |
| 10 | `POST /produtos` — criar produto sem nome | 400 | 400 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 11 | `POST /produtos` — criar produto categoria invalida | 400 | 400 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 12 | `POST /produtos` — criar produto com aspas | 500 | 201 | 🔒 `D'Agua` criado (antes: 500 syntax error) |
| 13 | `PUT /produtos/11` — atualizar produto | 200 | 200 | ✅ igual |
| 14 | `PUT /produtos/999` — atualizar produto 999 | 404 | 404 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 15 | `DELETE /produtos/11` — deletar produto sem pedidos | 200 | 200 | ✅ igual |
| 16 | `DELETE /produtos/11` — deletar produto de novo | 404 | 404 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 17 | `GET /usuarios` — listar usuarios | 200 | 200 | ✅ igual |
| 18 | `GET /usuarios/1` — usuario 1 | 200 | 200 | ✅ igual |
| 19 | `GET /usuarios/999` — usuario 999 | 404 | 404 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 20 | `POST /usuarios` — criar usuario | 201 | 201 | ✅ igual |
| 21 | `POST /usuarios` — criar usuario invalido | 400 | 400 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 22 | `POST /login` — login admin | 200 | 200 | ✅ igual + `token` assinado |
| 23 | `POST /login` — login novo usuario | 200 | 200 | ✅ igual + `token` assinado |
| 24 | `POST /login` — login falha | 401 | 401 | ✅ igual |
| 25 | `POST /login` — login sqli | 200 | 401 | 🔒 bypass de login bloqueado (antes: 200 como Admin) |
| 26 | `POST /pedidos` — criar pedido (produto 1) | 201 | 201 | ✅ igual |
| 27 | `POST /pedidos` — criar pedido sem estoque | 400 | 400 | ✅ igual |
| 28 | `POST /pedidos` — criar pedido produto inexistente | 400 | 400 | ✅ igual |
| 29 | `POST /pedidos` — criar pedido sem itens | 400 | 400 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 30 | `GET /pedidos` — listar pedidos | 200 | 200 | ✅ igual |
| 31 | `GET /pedidos/usuario/2` — pedidos usuario 2 | 200 | 200 | ✅ igual |
| 32 | `PUT /pedidos/1/status` — status pedido | 200 | 200 | ✅ igual |
| 33 | `PUT /pedidos/1/status` — status pedido invalido | 400 | 400 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 34 | `GET /relatorios/vendas` — relatorio vendas | 200 | 200 | ✅ igual |
| 35 | `DELETE /produtos/1` — deletar produto 1 (referenciado) | 200 | 200 | ✅ igual (agora soft delete: `ativo = 0`, a linha permanece) |
| 36 | `GET /pedidos` — listar pedidos apos delete | 200 | 200 | 🔧 histórico mostra **`Notebook Gamer`** (antes: `"Desconhecido"`) |
| 37 | `GET /pedidos/usuario/2` — pedidos usuario 2 apos delete | 200 | 200 | 🔧 histórico mostra **`Notebook Gamer`** (antes: `"Desconhecido"`) |
| 38 | `GET /produtos/1` — produto 1 apos delete | 404 | 404 | ✅ igual (produto inativo some do catálogo) |
| 39 | `GET /produtos` — listar produtos apos delete | 200 | 200 | ✅ igual (produto inativo fora da listagem) |
| 40 | `POST /pedidos` — novo pedido com produto 1 | 400 | 400 | ✅ igual (produto inativo rejeitado) |
| 41 | `DELETE /produtos/1` — deletar produto 1 de novo | 404 | 404 | ✅ status igual; envelope de erro unificado (+`sucesso`) |
| 42 | `GET /relatorios/vendas` — relatorio vendas apos delete | 200 | 200 | ✅ igual |
| 43 | `POST /admin/query` — admin query anonimo | 200 | 401 | 🔒 exige token de admin (antes: SQL arbitrário anônimo) |
| 44 | `POST /admin/query` — admin query com token | — | 200 | 🆕 SELECT único permitido para admin |
| 45 | `GET /nao-existe` — rota inexistente | 404 | 404 | ✅ igual |

**38 iguais ao baseline · 6 mudanças intencionais · 1 verificações novas · 0 erros 5xx** (antes: 1 erro 5xx)

## AP-10 / T-11B — exclusão de produto referenciado por pedido

Sequência: criar pedido com o produto 1 → `DELETE /produtos/1` → ler o histórico.

| DELETE /path | Estratégia | Leitura de histórico | Leitura de catálogo | Nova escrita | 2º delete |
|---|---|---|---|---|---|
| `DELETE /produtos/<id>` | soft delete via `ativo` | `Desconhecido` → **`Notebook Gamer`** | `GET /produtos/1` 404, fora da listagem | `POST /pedidos` com o produto → 400 | 404 |

O código não tem mais `DELETE FROM produtos` (`src/models/produto_model.py` faz `UPDATE produtos SET ativo = 0 WHERE id = ? AND ativo = 1`), e o placeholder `"Desconhecido"` foi removido: o histórico faz JOIN sem filtrar `ativo`.

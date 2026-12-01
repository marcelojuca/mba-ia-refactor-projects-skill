================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.14 (version not pinned) + Flask 3.1.1 (SQLite via sqlite3 raw driver)
Files:   4 analyzed | ~780 lines of code
Architecture: Pseudo-layered — `models.py`/`controllers.py` exist, but models hold business rules (desconto, estoque), controllers parse HTTP + validate + notify + query the DB directly, and `app.py` holds admin routes with raw SQL

## Summary
CRITICAL: 6 | HIGH: 5 | MEDIUM: 5 | LOW: 5

## Findings

### [CRITICAL] AP-02 SQL Injection in every query (including login)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299
Description: Todas as queries do repositório são montadas por concatenação com dados da requisição, ex.: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` (login, models.py:109-111), `"INSERT INTO produtos ... VALUES ('" + nome + "', '" + descricao + "', ..."` (models.py:47-50) e `query += " AND (nome LIKE '%" + termo + "%' ..."` (busca, models.py:289-299). `item["produto_id"]` vem do JSON sem conversão para `int` e também é concatenado (models.py:140, 155, 159, 165).
Impact: `email = "admin@loja.com' --"` autentica como administrador sem senha; `GET /produtos/busca?q=' UNION SELECT ...` exfiltra a tabela `usuarios`; nomes com apóstrofo (`D'Agua`) quebram o INSERT com HTTP 500.
Recommendation: Usar exclusivamente queries parametrizadas (`?` placeholders) em models por entidade (`ProdutoModel`, `UsuarioModel`, `PedidoModel`, `RelatorioModel`); a busca monta apenas a lista de cláusulas com placeholders e passa os valores como parâmetros. (T-02)

### [CRITICAL] AP-04 Unprotected administrative endpoints (reset do banco e SQL arbitrário)
File: app.py:47-57, 59-78, controllers.py:167-186
Description: `POST /admin/reset-db` executa `DELETE FROM` sem `WHERE` em `itens_pedido`, `pedidos`, `produtos` e `usuarios` (app.py:51-54) e `POST /admin/query` executa `cursor.execute(query)` com o SQL recebido em `dados.get("sql")` (app.py:62-69), inclusive escrita (`db.commit()` em app.py:75). Nenhum dos dois verifica identidade ou papel; o `POST /login` (controllers.py:167-186) não emite token algum, então não existe nenhum mecanismo de autorização no app. Varredura das rotas que escrevem na tabela `usuarios`: só existe `POST /usuarios` (controllers.py:146-165), que aceita apenas `nome`, `email`, `senha` e grava `tipo` com o default `'cliente'` (controllers.py:153-160 → models.py:122) — não há como criar conta privilegiada, nem rotas de update/delete de usuário, troca de senha/e-mail ou ativação de conta.
Impact: Qualquer cliente anônimo apaga todos os dados da loja ou executa SQL arbitrário (ex.: `UPDATE usuarios SET tipo='admin'`, `DROP TABLE pedidos`).
Recommendation: Implementar autenticação 17-B: `POST /login` passa a devolver um token assinado e com expiração (`itsdangerous`, já incluso no Flask; campo adicional `token` no envelope de resposta), verificado por guards `require_auth`/`require_role` (`Authorization: Bearer <token>`; 401 sem token válido, 403 para usuário autenticado sem papel). Operações protegidas:
  - `POST /admin/reset-db` → sempre → admin (`tipo = 'admin'`); anônimo 401, cliente 403, admin 200 como no baseline; as 4 exclusões numa única transação.
  - `POST /admin/query` → sempre → admin; além do guard, aceita somente **um único `SELECT` somente-leitura** (rejeita `;` adicional e qualquer comando que não comece com `SELECT` com 400; executa com `PRAGMA query_only = ON`). Admin com `SELECT` válido → 200 `{"dados", "sucesso"}` como no baseline.
  - `POST /usuarios` permanece público (cadastro de cliente): o corpo não aceita `tipo`, e isso deve continuar assim (campo `tipo` do corpo é ignorado).
  Nenhuma outra rota altera papel, estado de conta ou credenciais. CRUD de produtos, pedidos, listagem de usuários e relatório ficam públicos e vão para "Recommended follow-ups". (T-17)

### [CRITICAL] AP-05 Senhas armazenadas e comparadas em texto puro
File: models.py:109-111, 122-131, database.py:75-83
Description: `criar_usuario` grava `senha` exatamente como recebida (models.py:126-129); o seed insere `"admin123"`, `"123456"`, `"senha123"` em texto puro (database.py:76-78); o login compara a senha dentro do SQL: `WHERE email = '...' AND senha = '...'` (models.py:110).
Impact: Um vazamento do `loja.db` (ou o próprio `/admin/query`/`GET /usuarios`) expõe a senha real de todos os usuários.
Recommendation: Hash com `werkzeug.security.generate_password_hash` no cadastro e no seed; login busca apenas por e-mail e verifica com `check_password_hash` em código; linhas legadas em texto puro (bancos `loja.db` já existentes) são verificadas uma vez e regravadas com hash de forma transparente. (T-09)

### [CRITICAL] AP-06 Exposição de dados sensíveis (hash/senha, segredo, erros internos, PII em log)
File: models.py:83, 99, controllers.py:285-289, controllers.py:12, 22, 62, 96, 109, 126, 134, 144, 165, 186, 220, 227, 235, 255, 262, 292, app.py:77-78, controllers.py:161, 179, 182
Description: `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `"senha"` (models.py:83, 99); `GET /health` devolve `"secret_key": "minha-chave-****"`, `"db_path"` e `"debug"` (controllers.py:287-289); 17 handlers devolvem `{"erro": str(e)}` com o texto bruto da exceção (ex.: erros do SQLite com trechos da query); e-mails são impressos em log em cadastro/login (controllers.py:161, 179, 182).
Impact: Qualquer cliente anônimo obtém senhas de todos os usuários e a chave de assinatura do app (que passará a assinar tokens); mensagens de exceção revelam o schema e ajudam a explorar o AP-02.
Recommendation: Serializador de usuário com campos públicos (`id`, `nome`, `email`, `tipo`, `criado_em`) — sem `senha`; `/health` devolve apenas `status`, `database`, `counts`, `versao`, `ambiente` (remove `secret_key`, `db_path`, `debug`); erros 500 respondem a mensagem genérica `"Erro interno do servidor"` e o detalhe vai para o log; logs não registram e-mail. (T-10, T-07)

### [CRITICAL] AP-01 Hardcoded secret key
File: app.py:7, controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-****"` definido como literal e repetido literalmente na resposta do `/health`.
Impact: Com a chave pública no repositório (e no `/health`), qualquer um pode forjar tokens/sessões assinadas; impossível rotacionar por ambiente.
Recommendation: `config/settings.py` lê `SECRET_KEY` do ambiente (chave aleatória efêmera com warning quando ausente), além de `FLASK_DEBUG`, `HOST`, `PORT`, `DATABASE_PATH`, `TOKEN_MAX_AGE`, `CORS_ORIGINS`; variáveis documentadas em `.env.example`. (T-01)

### [CRITICAL] AP-03 God modules (sem separação de responsabilidades)
File: models.py:1-314, controllers.py:1-292, app.py:1-88, database.py:1-86
Description: `models.py` mistura acesso a dados de 4 entidades (produtos 4-70/285-314, usuários 72-131, pedidos 133-233/275-283, relatório 235-273) com regras de negócio (checagem/baixa de estoque 139-166, faixas de desconto 256-262); `controllers.py` faz parsing HTTP, validação, notificações e SQL direto (`health_check`, 264-274); `app.py` registra rotas, executa SQL bruto (47-78) e faz o bootstrap; `database.py` junta conexão, DDL e seed (7-86).
Impact: Nenhuma regra pode ser testada isoladamente; qualquer alteração arrisca todas as features (viola SRP).
Recommendation: Dividir em `src/models/` (um model por entidade + `database.py`), `src/controllers/` (regras e orquestração), `src/views/` (blueprints finos), `src/middlewares/` (erros, auth), `src/services/` (notificações, hash, tokens) e `src/config/`, com composição em `create_app`. (T-03)

### [HIGH] AP-10 Escritas não atômicas, overselling e exclusão que gera órfãos
File: models.py:133-169, models.py:65-70, models.py:196, 228, app.py:51-55
Description: `criar_pedido` faz `INSERT pedidos` + N × (`INSERT itens_pedido` + `UPDATE produtos SET estoque = estoque - ...`) sem transação explícita nem rollback (models.py:148-168): uma exceção no meio (ex.: item sem `quantidade`) deixa as escritas pendentes na conexão global compartilhada, que são persistidas pelo próximo `commit()` de outra requisição. O estoque é checado com leitura prévia (models.py:144) e decrementado sem condição — dois itens do mesmo produto ou requisições concorrentes vendem além do estoque. `DELETE FROM produtos` (models.py:68) remove produto referenciado por `itens_pedido`, e as leituras de histórico já esperam o órfão: `prod["nome"] if prod else "Desconhecido"` (models.py:196, 228). O reset (app.py:51-55) apaga 4 tabelas sem transação.
Impact: Pedidos parciais/corrompidos, estoque negativo e histórico de vendas mostrando "Desconhecido" no lugar do produto vendido.
Recommendation: `criar_pedido` numa única transação (`with conn:`), com baixa condicional `UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` checando `rowcount` (0 → 400 "Estoque insuficiente" e rollback); `POST /admin/reset-db` numa transação. Estratégia T-11B por rota de exclusão:
  - `DELETE /produtos/<id>` → soft delete via `ativo` (`UPDATE produtos SET ativo = 0 WHERE id = ? AND ativo = 1`; desconhecido ou já excluído → 404; mesmo 200/body no caminho feliz). Leituras de catálogo (`GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `PUT /produtos/<id>`) e novas escritas (`POST /pedidos`) tratam produto inativo como inexistente; leituras de histórico (`GET /pedidos`, `GET /pedidos/usuario/<id>`) fazem JOIN sem filtro de `ativo` e o placeholder `"Desconhecido"` é removido.
  - `usuarios` (referenciada por `pedidos.usuario_id`) não possui rota de exclusão — nada a aplicar. (T-11)

### [HIGH] AP-07 Regras de negócio e SQL na camada HTTP
File: controllers.py:24-62, 64-96, 188-220, 237-255, 264-292, app.py:47-78, models.py:256-262
Description: Os handlers HTTP concentram validação de domínio (preço/estoque/categoria, controllers.py:43-54, 87-90), orquestração do pedido + notificações (`print("ENVIANDO EMAIL...")`, controllers.py:203-210), regras de transição de status com efeitos (controllers.py:242-250) e consultas SQL diretas (`health_check`, controllers.py:266-274; rotas admin, app.py:49-76). A regra de desconto do relatório (`if faturamento > 10000: desconto = faturamento * 0.1`) mora na camada de dados (models.py:256-262).
Impact: Regras não reutilizáveis nem testáveis sem HTTP; viola SRP/MVC.
Recommendation: Views (blueprints) apenas leem a requisição, chamam um controller e formatam a resposta; controllers (`ProdutoController`, `UsuarioController`, `PedidoController`, `RelatorioController`, `SistemaController`, `AdminController`) concentram regras e orquestração; models só acessam dados; o cálculo de desconto vai para o `RelatorioController`. (T-04)

### [HIGH] AP-09 Conexão global mutável compartilhada entre threads
File: database.py:4-10
Description: `db_connection = None` em nível de módulo, reatribuído via `global db_connection` e aberto com `sqlite3.connect(db_path, check_same_thread=False)` — uma única conexão serve todas as requisições/threads.
Impact: Requisições concorrentes compartilham a mesma transação (commits/rollbacks de uma afetam outra, ver AP-10); estado oculto impede testes.
Recommendation: Classe `Database` com uma conexão por requisição em `flask.g`, fechada no `teardown_appcontext`, com `PRAGMA foreign_keys = ON`; schema/seed executados uma vez no `create_app`. (T-06)

### [HIGH] AP-12 Debug ligado e bind público hardcoded
File: app.py:8, app.py:88, app.py:9
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)` — o debugger do Werkzeug fica exposto em todas as interfaces; `CORS(app)` libera qualquer origem sem configuração.
Impact: Debugger interativo exposto = execução remota de código; configuração de produção impossível sem editar código.
Recommendation: `FLASK_DEBUG` (default desligado), `HOST` (default `127.0.0.1`), `PORT` (default `5000`) e `CORS_ORIGINS` (default `*`, aceitável porque a autenticação é por header `Bearer`, sem cookies) lidos de `config/settings.py`. (T-01)

### [HIGH] AP-08 Acoplamento a singleton de banco e ausência de composition root
File: app.py:4, controllers.py:3, models.py:1, app.py:6-30
Description: `from database import get_db` importado diretamente em `app.py`, `controllers.py` e `models.py`; `app = Flask(__name__)` e todas as rotas são criados como efeito colateral do import (app.py:6-30); não existe app factory.
Impact: Impossível trocar banco ou serviços em testes; todo módulo depende de concretos (DIP).
Recommendation: `create_app(settings=None)` em `src/app.py` instancia `Database`, models, services e controllers e os injeta nos blueprints; `app.py` na raiz só chama `create_app()` e preserva `python app.py`. (T-05)

### [MEDIUM] AP-13 Consultas N+1 em pedidos e relatório
File: models.py:171-201, 203-233, 239-254, 139-161, controllers.py:266-274
Description: `get_pedidos_usuario`/`get_todos_pedidos` executam 1 query de pedidos + 1 por pedido (`itens_pedido`) + 1 por item (`SELECT nome FROM produtos`) — 1 + N + N·M queries; `relatorio_vendas` faz 5 queries separadas (COUNT/SUM e três `COUNT ... WHERE status = '...'`); `criar_pedido` lê cada produto duas vezes (models.py:140, 155); o health faz 3 COUNTs separados.
Impact: Tempo de resposta cresce linearmente com o histórico de pedidos.
Recommendation: Pedidos com 2 queries (pedidos + itens com `JOIN produtos`, agrupados em memória); relatório com uma query agregada (`COUNT`, `SUM`, `SUM(CASE WHEN status = ...)`); `criar_pedido` lê os produtos uma única vez. (T-08)

### [MEDIUM] AP-14 Validação ausente, insegura e duplicada
File: controllers.py:28-50, 72-90, 118-121, 169-170, 195-201, 239-245, models.py:144-146
Description: `preco < 0`/`estoque < 0` sem checar tipo (`"preco": "abc"` → `TypeError` → 500); validação copiada entre criar (28-54) e atualizar (72-90), sendo que o update não valida tamanho do nome nem categoria (permite `categoria` inválida); `dados.get(...)` com corpo ausente em login e status (controllers.py:169-170, 239-240) → 500; `float(preco_min)` sem try (118-121) → 500; itens do pedido sem validação de `produto_id`/`quantidade` — `quantidade: -5` passa na checagem `estoque < quantidade` (models.py:144), gera total negativo e aumenta o estoque; `PUT /pedidos/<id>/status` responde 200 para pedido inexistente; `usuario_id` inexistente gera pedido órfão.
Impact: Erros 500 para entradas triviais, regras divergentes entre endpoints e manipulação de estoque/preço via quantidades negativas.
Recommendation: `controllers/validators.py` com validadores reutilizados por criar/atualizar produto (nome 2–200, preço/estoque numéricos ≥ 0, categoria válida), busca (`preco_min`/`preco_max` numéricos → 400), pedido (`usuario_id` existente, itens com `produto_id` inteiro e `quantidade` inteira > 0), login/status (corpo ausente → 400); views usam `request.get_json(silent=True) or {}`; status de pedido inexistente → 404. (T-14)

### [MEDIUM] AP-16 Tratamento de erros inconsistente e repetido
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292, app.py:77-78
Description: 17 blocos `except Exception as e` copiados em todos os handlers; não existe `@app.errorhandler`; os formatos de erro variam: `{"erro"}`, `{"erro", "sucesso": False}` (controllers.py:20, 183, 206) e `{"status": "erro", "detalhes"}` (controllers.py:292).
Impact: Clientes não podem confiar no formato do erro; falhas reais ficam escondidas.
Recommendation: Erros de domínio (`ValidationError` 400, `UnauthorizedError` 401, `ForbiddenError` 403, `NotFoundError` 404) lançados pelos controllers e um handler central que responde `{"erro": <mensagem>, "sucesso": false}`; exceções inesperadas → log + 500 genérico; 404/405 do Flask preservados. (T-07)

### [MEDIUM] AP-15 Duplicação de mapeamentos e regras
File: models.py:12-21, 31-40, 304-313, models.py:79-86, 95-102, models.py:171-201, 203-233, controllers.py:28-50, 72-90
Description: O mapeamento linha→dict de produto aparece 3 vezes, o de usuário 2 vezes; `get_pedidos_usuario` e `get_todos_pedidos` são idênticos exceto pelo `WHERE`; as validações de produto são copiadas entre criar e atualizar.
Impact: Correções precisam ser aplicadas N vezes e já divergiram (o update valida menos que o create).
Recommendation: Um único serializador por entidade, uma única função de montagem de pedidos parametrizada por filtro e um único validador de produto. (T-15, T-04)

### [MEDIUM] AP-18 Efeitos colaterais e infraestrutura no lugar errado
File: controllers.py:208-210, 247-250, database.py:14-84
Description: Notificações simuladas com `print("ENVIANDO EMAIL: ...")`, `print("ENVIANDO SMS...")`, `print("NOTIFICAÇÃO: Pedido ... aprovado")` dentro dos controllers; DDL e seed executados dentro de `get_db()` junto com a abertura da conexão.
Impact: Domínio acoplado à infraestrutura; impossível substituir/silenciar notificações em testes; criar o schema depende de quem chamar `get_db()` primeiro.
Recommendation: `services/notification_service.py` (adaptador com logging) injetado no `PedidoController`; schema e seed em funções próprias de `models/database.py` chamadas pelo `create_app`. (T-05)

### [LOW] AP-19 Números e strings mágicos
File: models.py:247-262, controllers.py:47-54, 242, app.py:88, controllers.py:285-286
Description: Faixas de desconto `10000/0.1`, `5000/0.05`, `1000/0.02` (models.py:257-262); status literais `'pendente'`, `'aprovado'`, `'cancelado'` (models.py:247-253, controllers.py:242); lista de categorias e limites `2`/`200` inline (controllers.py:47-54); porta `5000` (app.py:88); `"1.0.0"`/`"producao"` (controllers.py:285-286).
Impact: Significado escondido; mudar uma regra exige caçar literais.
Recommendation: Constantes nomeadas (`STATUS_VALIDOS`, `CATEGORIAS_VALIDAS`, `FAIXAS_DESCONTO`, `NOME_MIN/MAX`, `VERSAO_API`) e porta/ambiente via settings. (T-15)

### [LOW] AP-22 `print` usado como logging
File: app.py:56, 83-86, controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250
Description: 19 chamadas `print(...)` para mensagens operacionais e erros (ex.: `print("ERRO CRITICO ao criar pedido: " + str(e))`).
Impact: Sem níveis nem estrutura; impossível silenciar ou encaminhar; vaza PII (ver AP-06).
Recommendation: `logging.getLogger(__name__)` com níveis adequados; sem e-mail nos logs. (T-16)

### [LOW] AP-21 Imports não utilizados
File: models.py:2, database.py:2
Description: `import sqlite3` em `models.py` e `import os` em `database.py` nunca são referenciados.
Impact: Ruído e dependências enganosas.
Recommendation: Remover. (T-16)

### [LOW] AP-20 Nomes ruins
File: controllers.py:14, 56, 64, 98, 160, models.py:24, 54, 65, 89, 187-193, 219-225
Description: Parâmetro/variável `id` sombreando o builtin (`def buscar_produto(id)`, `id = models.criar_produto(...)`); cursores numerados `cursor2`, `cursor3`; `prod`, `e`.
Impact: Legibilidade.
Recommendation: Renomear internamente (`produto_id`, `usuario_id`, `itens`), mantendo os nomes públicos de rota e de campos. (T-16)

### [LOW] AP-23 Código verboso e não idiomático
File: models.py:9-22, 63, 70, 283, controllers.py:200
Description: Loops manuais `result.append({...})` campo a campo onde `dict(row)`/comprehension bastam; funções que sempre retornam `True` e cujo retorno é ignorado (models.py:63, 70, 283); condição redundante `if not itens or len(itens) == 0` (controllers.py:200).
Impact: Legibilidade.
Recommendation: Comprehensions/serializadores, retornar `rowcount` útil (usado para 404) e remover a condição redundante. (T-16)

## Deprecated APIs
No deprecated API usage detected for Python 3.14 + Flask 3.1.1 + sqlite3 (app booted and exercised with `python -W default`: no warnings).

## Endpoint contract (to preserve in Phase 3)
| Method | Path | Handler |
|---|---|---|
| GET | / | app.py:32 |
| GET | /produtos | controllers.py:5 |
| GET | /produtos/busca | controllers.py:111 |
| GET | /produtos/<int:id> | controllers.py:14 |
| POST | /produtos | controllers.py:24 |
| PUT | /produtos/<int:id> | controllers.py:64 |
| DELETE | /produtos/<int:id> | controllers.py:98 |
| GET | /usuarios | controllers.py:128 |
| GET | /usuarios/<int:id> | controllers.py:136 |
| POST | /usuarios | controllers.py:146 |
| POST | /login | controllers.py:167 |
| POST | /pedidos | controllers.py:188 |
| GET | /pedidos | controllers.py:229 |
| GET | /pedidos/usuario/<int:usuario_id> | controllers.py:222 |
| PUT | /pedidos/<int:pedido_id>/status | controllers.py:237 |
| GET | /relatorios/vendas | controllers.py:257 |
| GET | /health | controllers.py:264 |
| POST | /admin/reset-db | app.py:47 |
| POST | /admin/query | app.py:59 |

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]

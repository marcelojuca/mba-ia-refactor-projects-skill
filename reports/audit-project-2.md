================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js, version not pinned; v22.20.0 local) + Express ^4.18.2 (installed 4.22.1) (SQLite in-memory via sqlite3 5.1.7, raw callback driver)
Files:   3 analyzed | ~180 lines of code
Architecture: Monolithic — `src/AppManager.js` owns DB connection, schema, seed, 3 routes, payment rule and report aggregation

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 4 | LOW: 4

## Findings

### [CRITICAL] AP-04 Unprotected administrative and destructive endpoints
File: src/AppManager.js:80-129, 131-137
Description: `GET /api/admin/financial-report` (receita e nomes de todos os alunos) e `DELETE /api/users/:id` (exclusão de contas de usuário) não têm nenhuma verificação de identidade ou papel. O app não possui login nem coluna de papel (`users` = `id, name, email, pass`), e as únicas escritas em `users` são o INSERT do checkout (sem campo de privilégio) e o DELETE; não há rota que altere `pass`/`email` de conta existente.
Impact: Qualquer chamador anônimo lê dados financeiros e PII de todos os alunos e apaga qualquer conta.
Recommendation: Guard por token administrativo estático lido de `ADMIN_TOKEN` (header `X-Admin-Token`, comparação em tempo constante; sem `ADMIN_TOKEN` configurado o endpoint fica bloqueado), pois o app não tem login nem papéis. Operações protegidas:
  - `GET /api/admin/financial-report` (sempre) → admin (`X-Admin-Token` válido)
  - `DELETE /api/users/:id` (sempre) → admin (`X-Admin-Token` válido)
Sem token ou com token errado → 403; admin → status/corpo originais. (T-17, 17-A)

### [CRITICAL] AP-01 Hardcoded credentials and secrets
File: src/utils.js:1-7
Description: Objeto `config` com literais: `dbUser: "admin_master"`, `dbPass: "senha_****"`, `paymentGatewayKey: "pk_live_****"`, `smtpUser: "no-reply@****"`, `port: 3000`.
Impact: Quem tem acesso ao repositório obtém a chave de produção do gateway e a senha do banco; não há como rotacionar por ambiente.
Recommendation: Criar `src/config/index.js` lendo `PAYMENT_GATEWAY_KEY`, `ADMIN_TOKEN` e `PORT` (default 3000) de `process.env`; remover `dbUser`, `dbPass` e `smtpUser` (não usados — SQLite em memória, sem SMTP); documentar as variáveis em `.env.example`. (T-01)

### [CRITICAL] AP-06 Sensitive data exposure in logs
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão e a chave do gateway em cada checkout (confirmado no boot: `Processando cartão 4111 na chave pk_live_****`).
Impact: Violação PCI-DSS/LGPD; qualquer leitor de log obtém cartões e a chave de produção.
Recommendation: Remover o log; o adaptador de pagamento registra apenas os 4 últimos dígitos mascarados (`****4444`) e nunca a chave. (T-10)

### [CRITICAL] AP-05 Insecure password storage
File: src/utils.js:17-23, src/AppManager.js:18, 68
Description: `badCrypto(pwd)` concatena `Buffer.from(pwd).toString('base64').substring(0, 2)` e trunca em 10 caracteres — reversível e com colisões triviais; o seed grava `pass = '123'` em texto puro; sem `pwd` a senha vira o default conhecido `"123456"`.
Impact: Um vazamento do banco expõe todas as senhas; contas criadas sem senha têm senha previsível.
Recommendation: `services/passwordHasher.js` com `crypto.scrypt` + salt aleatório (stdlib, sem nova dependência), formato `scrypt$salt$hash`; aplicar também ao usuário do seed; quando `pwd` não vier, gerar senha aleatória (`crypto.randomBytes`) em vez de `"123456"`. (T-09)

### [CRITICAL] AP-03 God Class
File: src/AppManager.js:1-141
Description: `AppManager` concentra conexão (`:7`), schema e seed (`:10-23`), registro de rotas HTTP (`:25-137`), regra de pagamento (`:45-48`), persistência (`:50-57`, `:69`, `:133`) e agregação do relatório (`:83-128`).
Impact: Nada pode ser testado isoladamente; qualquer alteração arrisca todos os fluxos (viola SRP).
Recommendation: Dividir em `config/`, `models/` (database, user, course, enrollment, payment, auditLog, financialReport), `services/` (paymentGateway, passwordHasher, logger), `controllers/` (checkout, user, financialReport), `routes/`, `middlewares/` (errorHandler, adminAuth, asyncHandler) e composition root em `app.js`; remover `AppManager.js` e `utils.js`. (T-03)

### [HIGH] AP-10 Non-atomic checkout and orphaning user delete
File: src/AppManager.js:50-61, 69-71, 113, 131-137
Description: O checkout faz INSERT em `users` → `enrollments` → `payments` → `audit_logs` em callbacks separados, sem `BEGIN/COMMIT`; qualquer falha intermediária deixa matrícula sem pagamento (confirmado: com `card` numérico o usuário é criado e o processo cai antes da matrícula). `DELETE /api/users/:id` apaga a linha em `users` sem olhar `enrollments.user_id` (histórico com `payments`); a própria resposta admite: "as matrículas e pagamentos ficaram sujos no banco". O relatório já espera órfãos: `student: user ? user.name : 'Unknown'` (confirmado: após `DELETE /api/users/1` o relatório mostra `"student":"Unknown"`). `users` não tem coluna de atividade. Não há `FOREIGN KEY`.
Impact: Dados parciais e órfãos corrompem o relatório financeiro (alunos "Unknown", receita sem dono).
Recommendation:
  - Checkout: criação de usuário (quando novo) + matrícula + pagamento + audit log em **uma transação** (`BEGIN`/`COMMIT`, `ROLLBACK` em erro), executada só após a aprovação do pagamento.
  - `DELETE /api/users/:id → 409 while referenced` (usuário com matrículas → 409 e a linha permanece; `users` não tem flag de atividade e matrículas/pagamentos são histórico, nunca cascade); sem referências → DELETE com status 200 original; id inexistente → 404.
  - Declarar `FOREIGN KEY` em `enrollments.user_id/course_id` e `payments.enrollment_id` com `PRAGMA foreign_keys = ON`.
  - Remover o fallback `'Unknown'` do relatório (o JOIN não pode mais falhar). (T-11, T-11B)

### [HIGH] AP-14 Missing input validation crashes the process
File: src/AppManager.js:29-35, 46, 132
Description: Os campos são usados sem checagem de tipo: `if (!u || !e || !cid || !cc)` só testa truthiness. Com `"card": 4111` (número), `cc.startsWith("4")` lança `TypeError` dentro do callback do sqlite3, fora do Express — **o processo Node termina** (confirmado: `TypeError: cc.startsWith is not a function`, exit code 1). `req.params.id` também não é validado. Elevado de MEDIUM para HIGH: uma única requisição anônima derruba a API inteira (DoS).
Impact: Qualquer cliente derruba o serviço com um payload malformado.
Recommendation: `controllers/validators.js` para `POST /api/checkout`: `usr`, `eml`, `card` strings não vazias, `c_id` inteiro positivo (número ou string numérica), `pwd` string opcional → 400 `Bad Request` caso contrário; `:id` de `DELETE /api/users/:id` inteiro positivo, senão 404. Erros assíncronos sempre chegam ao middleware de erro. (T-14)

### [HIGH] AP-07 Business logic in route handlers
File: src/AppManager.js:28-78, 80-129
Description: O handler de `POST /api/checkout` (50 linhas) valida, busca curso/usuário, cria usuário, decide pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`), grava matrícula/pagamento/auditoria e cacheia; o de `GET /api/admin/financial-report` agrega receita e alunos manualmente.
Impact: Regras de negócio não podem ser reutilizadas nem testadas sem HTTP.
Recommendation: Rotas finas em `routes/` → `controllers/checkoutController.js` (orquestração do checkout), `controllers/financialReportController.js` e `controllers/userController.js`; regra de aprovação em `services/paymentGateway.js`; SQL apenas em `models/`. (T-04)

### [HIGH] AP-11 Callback hell
File: src/AppManager.js:37-77, 83-128, 57, 92, 104, 106, 133
Description: Até 6 níveis de callbacks aninhados no checkout e no relatório; contadores manuais `coursesPending--` / `enrPending--` para saber quando responder; `err` ignorado em `:57`, `:92` (`enrollments.length` em `undefined` se houver erro), `:104`, `:106` e `:133`.
Impact: Erros silenciados, ordem da resposta não determinística (confirmado: a ordem dos cursos no relatório muda entre chamadas), risco de dupla resposta.
Recommendation: Wrapper promisificado (`run/get/all/transaction`) em `models/database.js` e `async/await` em models e controllers, com `asyncHandler` encaminhando rejeições ao middleware de erro. (T-12)

### [HIGH] AP-09 Global mutable state
File: src/utils.js:9-15, src/AppManager.js:59
Description: `let globalCache = {}` e `let totalRevenue = 0` no módulo; `logAndCache` grava `last_checkout_<userId>` em `globalCache` a cada checkout e nunca lê nem limpa.
Impact: Memória cresce sem limite (um item por usuário), estado compartilhado oculto entre requisições.
Recommendation: Remover `globalCache`, `logAndCache` e `totalRevenue` (nenhum leitor existe); o evento passa a ser registrado pelo logger. (T-06)

### [HIGH] AP-08 Tight coupling / no dependency injection
File: src/AppManager.js:7, src/app.js:8-10
Description: `this.db = new sqlite3.Database(':memory:')` no construtor; `new AppManager()` cria tudo; dependências concretas importadas de `./utils`.
Impact: Impossível substituir banco ou gateway em testes (viola DIP).
Recommendation: Composition root em `src/app.js` (`createApp({ config, db })`): cria conexão → models → services → controllers → routes, injetando por construtor. (T-05)

### [MEDIUM] AP-13 N+1 queries in the financial report
File: src/AppManager.js:83-106
Description: 1 query de cursos + 1 `SELECT * FROM enrollments WHERE course_id = ?` por curso + 2 queries (`users`, `payments`) por matrícula: 1 + C + 2E consultas.
Impact: O tempo do relatório cresce linearmente com as matrículas.
Recommendation: Uma única query `courses LEFT JOIN enrollments JOIN users LEFT JOIN payments` ordenada por curso e matrícula em `models/financialReportModel.js`, agrupada em memória pela view; mesmo formato `[{course, revenue, students:[{student, paid}]}]`. (T-08)

### [MEDIUM] AP-16 Inconsistent / absent error handling
File: src/AppManager.js:35, 38, 41, 48, 51, 55, 70, 84, 133-135
Description: Cada handler monta seus próprios erros em texto puro (`"Erro DB"`, `"Erro Matrícula"`, `"Erro Pagamento"`); vários callbacks ignoram `err`; não existe middleware `(err, req, res, next)`.
Impact: Falhas reais são escondidas ou derrubam o processo; o tratamento de erro está espalhado.
Recommendation: Classes `HttpError` (`BadRequest`, `NotFound`, `Forbidden`, `Conflict`) + `middlewares/errorHandler.js` central que responde `res.status(status).send(message)` — mantém o formato de texto puro e as mensagens/status atuais (`400 Bad Request`, `404 Curso não encontrado`, `400 Pagamento recusado`) — e 500 genérico com log do erro. (T-07)

### [MEDIUM] AP-18 Infrastructure and side effects in the wrong place
File: src/AppManager.js:10-23, 45-46
Description: Schema e seed estão no mesmo método da conexão (`initDb`); a integração de pagamento é simulada inline no handler.
Impact: Infraestrutura acoplada ao domínio; seed não pode ser separado nem trocado.
Recommendation: `models/database.js` (conexão + schema), `models/seed.js` (dados iniciais, com senha hasheada), `services/paymentGateway.js` (adaptador com a chave injetada). (T-05)

### [MEDIUM] AP-17 Deprecated / legacy APIs
File: src/AppManager.js:1, 37-136
Description: Uso exclusivamente callback do driver `sqlite3` onde `util.promisify`/`async-await` se aplica; `require('sqlite3').verbose()` ativo no caminho de produção. Nenhum aviso de depreciação em runtime (`node --trace-deprecation`, Node 22.20.0).
Impact: Mantém o callback hell e adiciona overhead de stack trace em produção.
Recommendation: Wrapper promisificado em `models/database.js`; chamar `.verbose()` apenas quando `NODE_ENV === 'development'`. (T-13)

### [LOW] AP-19 Magic numbers and strings
File: src/AppManager.js:21, 46, 68, 108, src/utils.js:6
Description: `"PAID"` / `"DENIED"` repetidos, regra `cc.startsWith("4")`, senha default `"123456"`, porta `3000`.
Impact: Significado escondido; mudar a regra exige caçar literais.
Recommendation: `PaymentStatus = { PAID, DENIED }` e `APPROVED_CARD_PREFIX` em constantes; porta via config. (T-15)

### [LOW] AP-20 Poor naming
File: src/AppManager.js:4, 29-33, src/utils.js:1, 17
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`; classe `AppManager`; função `badCrypto`; `utils.js` guardando configuração.
Impact: Intenção oculta e nomes enganosos.
Recommendation: Nomes internos `name`, `email`, `password`, `courseId`, `cardNumber`, mantendo os campos públicos `usr`, `eml`, `pwd`, `c_id`, `card`. (T-16)

### [LOW] AP-21 Unused variables and dead code
File: src/utils.js:2-3, 5, 10, 25, src/AppManager.js:2
Description: `totalRevenue` importado em `AppManager.js:2` e nunca usado; `dbUser`, `dbPass`, `smtpUser` nunca lidos; `globalCache` exportado sem consumidor.
Impact: Ruído e dependências enganosas.
Recommendation: Remover junto com `utils.js`. (T-16)

### [LOW] AP-22 console.log as logging
File: src/AppManager.js:45, src/utils.js:13, src/app.js:13
Description: `console.log` para eventos operacionais (`[LOG] Salvando no cache`, boot, pagamento).
Impact: Sem níveis nem estrutura; já vaza dados (AP-06).
Recommendation: `services/logger.js` com níveis (`info`/`warn`/`error`) e silenciável por `LOG_LEVEL`. (T-16)

## Deprecated APIs
| Location | Deprecated API | Modern replacement |
|---|---|---|
| src/AppManager.js:37-136 | callback-only `sqlite3` usage (`db.get/all/run(sql, params, cb)`) | `util.promisify`-style wrapper + `async`/`await` |
| src/AppManager.js:1 | `require('sqlite3').verbose()` in production path | enable only when `NODE_ENV === 'development'` |

## Endpoint contract (to preserve in Phase 3)
| Method | Path | Handler |
|---|---|---|
| POST | /api/checkout | src/AppManager.js:28 |
| GET | /api/admin/financial-report | src/AppManager.js:80 |
| DELETE | /api/users/:id | src/AppManager.js:131 |

Framework defaults also preserved: unknown routes → Express 404 (`Cannot GET ...`); body parsed by `express.json()`.

================================
Total: 19 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]

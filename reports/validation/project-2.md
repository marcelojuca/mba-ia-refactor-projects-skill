# Validação pós-refatoração — Projeto 2 (ecommerce-api-legacy)

Gerado com um smoke test HTTP independente (fora da skill), na 2ª execução da skill (após a regra T-11B): a mesma lista de requisições foi enviada à aplicação **original** (commit `6d1ce62`) e à **refatorada**, cada uma com o banco em memória recém-criado (seed: usuário 1 `Leonan` com matrícula e pagamento no curso 1).

## Boot da aplicação refatorada

```
$ ADMIN_TOKEN=*** npm start
2026-12-01T16:11:32.557Z WARN PAYMENT_GATEWAY_KEY não configurada; gateway em modo simulado
2026-12-01T16:11:32.563Z INFO LMS API rodando na porta 3000
2026-12-01T16:11:34.351Z INFO Pagamento aprovado para cartão ****4444 (valor 497)
2026-12-01T16:11:34.399Z INFO Checkout concluído: curso Docker, usuário 2, matrícula 2
2026-12-01T16:11:34.422Z INFO Pagamento recusado para cartão ****4444 (valor 997)
2026-12-01T16:11:35.589Z INFO Pagamento aprovado para cartão ****4444 (valor 497)
2026-12-01T16:11:35.590Z INFO Checkout concluído: curso Docker, usuário 1, matrícula 3
```

## Comparação antes × depois

| # | Request | Antes | Depois | Resultado |
|---|---|---|---|---|
| 1 | `POST /api/checkout` — novo usuário, curso 2 | 200 | 200 | ✅ igual |
| 2 | `POST /api/checkout` — pagamento recusado | 400 | 400 | ✅ igual (o usuário não é mais criado quando o pagamento é recusado) |
| 3 | `POST /api/checkout` — curso inexistente | 404 | 404 | ✅ igual |
| 4 | `POST /api/checkout` — `card` numérico | 💥 processo cai (`cc.startsWith is not a function`) | 400 | 🔧 servidor continua de pé |
| 5 | `GET /api/admin/financial-report` — sem token | 200 | 403 | 🔒 relatório exige `X-Admin-Token` |
| 6 | `GET /api/admin/financial-report` — com token | 200 | 200 | ✅ igual |
| 7 | `DELETE /api/users/1` — sem token | 200 | 403 | 🔒 exclusão exige `X-Admin-Token` |
| 8 | `DELETE /api/users/1` — com token, usuário com matrícula/pagamento | 200 (`…matrículas e pagamentos ficaram sujos no banco`) | **409** | 🔧 T-11B: histórico preservado, a linha permanece |
| 9 | `GET /api/admin/financial-report` — após o delete | 200, aluno **`"Unknown"`** | 200, aluno **`"Leonan"`** | 🔧 sem órfão no relatório financeiro |
| 10 | `POST /api/checkout` — Leonan compra de novo após o delete | 200 | 200 | ✅ igual |
| 11 | `DELETE /api/users/999` — id inexistente | 200 | 404 | 🔧 404 em vez de "deletado" |

**5 iguais ao baseline · 6 mudanças intencionais · 0 erros 5xx** (antes: 1 queda do processo)

## AP-10 / T-11B — exclusão de usuário referenciado por matrícula/pagamento

| DELETE /path | Estratégia | Leitura de histórico | Nova escrita | 2º delete |
|---|---|---|---|---|
| `DELETE /api/users/:id` | 409 enquanto referenciado (`users` não tem flag de atividade; matrículas/pagamentos são histórico, nunca cascade) | relatório mantém `Leonan` (antes: `"Unknown"`) | checkout do mesmo usuário → 200 | 409 de novo |

O schema declara `FOREIGN KEY` (sem `ON DELETE CASCADE`) com `PRAGMA foreign_keys = ON`, e o fallback `'Unknown'` foi removido do relatório. Um usuário sem matrículas continua sendo apagado com 200 (verificado pela skill em processo, porque todo usuário criado via HTTP nasce com matrícula).

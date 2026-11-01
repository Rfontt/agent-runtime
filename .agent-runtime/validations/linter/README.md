# Linter-owned validations

These rule ids remain part of the validation contract, but their enforcement belongs to
`golangci-lint` once it is installed in the governed project. They are intentionally absent from the
Python runner and eval.

| Rule id | Linter | Intended enforcement |
|---|---|---|
| `DOMAIN-ARCH-01` | `depguard` | Reject `application`, `adapters`, `net/http`, `database/sql` and `github.com/gin-gonic/gin` imports from domain packages. |
| `APPLICATION-ARCH-01` | `depguard` | Reject `adapters`, `net/http`, `database/sql` and `github.com/gin-gonic/gin` imports from application packages. |
| `ADAPTERS-HTTP-CONV-01` | `depguard` | Reject domain and application imports from HTTP request and response DTO packages. |
| `ADAPTERS-HTTP-DESIGN-01` | `forbidigo` | Reject direct five-hundred `ctx.JSON`/`AbortWithStatusJSON`/`Status` calls and `http.Error` in HTTP handlers; use `writeError`. |

No linter configuration or binary is included in this change. `golangci-lint` is not installed and must
not be installed by the validation runner.

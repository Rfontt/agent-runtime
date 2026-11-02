# templates — response

```go
type {Action}{Name}Response struct {
	{Field} {Type} `json:"{field_snake}"`
}

func New{Action}{Name}Response(result *command.{Action}{Name}Result) {Action}{Name}Response
```

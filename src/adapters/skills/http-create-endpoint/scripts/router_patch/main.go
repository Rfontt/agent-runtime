package main

import (
	"fmt"
	"go/ast"
	"go/format"
	"go/parser"
	"go/token"
	"os"
	"strings"
)

func main() {
	if len(os.Args) < 6 {
		fmt.Fprintf(os.Stderr, "Usage: router_patch <file> <name> <action> <method> <route>\n")
		os.Exit(1)
	}

	filePath := os.Args[1]
	name := os.Args[2]
	action := os.Args[3]
	method := os.Args[4]
	route := os.Args[5]

	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, filePath, nil, parser.ParseComments)
	if err != nil {
		fmt.Fprintf(os.Stderr, "parse error: %v\n", err)
		os.Exit(1)
	}

	handlerVar := fmt.Sprintf("%sHandler", strings.ToLower(name))
	routeExpr := fmt.Sprintf("\"%s\"", route)
	stmtStr := fmt.Sprintf("\trouter.%s(%s, %s.%s)", method, routeExpr, handlerVar, action)

	inserted := false

	var insertAfter ast.Stmt
	ast.Inspect(f, func(n ast.Node) bool {
		if inserted {
			return false
		}
		assign, ok := n.(*ast.AssignStmt)
		if !ok || len(assign.Lhs) != 1 {
			return true
		}
		ident, ok := assign.Lhs[0].(*ast.Ident)
		if !ok || ident.Name != handlerVar {
			return true
		}
		insertAfter = assign
		return false
	})

	if insertAfter == nil {
		fmt.Fprintf(os.Stderr, "could not find '%s := ...' in %s\n", handlerVar, filePath)
		os.Exit(1)
	}

	body, ok := f.Decls[0].(*ast.FuncDecl)
	if !ok {
		fmt.Fprintf(os.Stderr, "could not find function body\n")
		os.Exit(1)
	}

	newStmts := make([]ast.Stmt, 0, len(body.Body.List)+1)
	for _, stmt := range body.Body.List {
		newStmts = append(newStmts, stmt)
		if stmt == insertAfter {
			newStmt := &ast.ExprStmt{}
			fmt.Sscanf(stmtStr, "\trouter.%s(%s, %s.%s)", &method, &routeExpr, &handlerVar, &action)
			newStmts = append(newStmts, newStmt)
			inserted = true
		}
	}

	if inserted {
		body.Body.List = newStmts
	} else {
		body.Body.List = append(body.Body.List, parseStmt(stmtStr))
	}

	out, err := os.Create(filePath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "write error: %v\n", err)
		os.Exit(1)
	}
	defer out.Close()

	if err := format.Node(out, fset, f); err != nil {
		fmt.Fprintf(os.Stderr, "format error: %v\n", err)
		os.Exit(1)
	}

	fmt.Println("route added")
}

func parseStmt(s string) ast.Stmt {
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, "", "package main; func _() { "+s+" }", 0)
	if err != nil {
		return &ast.EmptyStmt{}
	}
	return f.Decls[0].(*ast.FuncDecl).Body.List[0]
}
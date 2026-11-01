package handler

import (
	"context"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"

	"project/internal/application/product/command"

	"github.com/gin-gonic/gin"
)

func TestMain(m *testing.M) {
	gin.SetMode(gin.TestMode)
	os.Exit(m.Run())
}

type fakeCreateProductUseCase struct {
	result command.CreateProductResult
	err    error
	calls  []command.CreateProductCommand
}

func (f *fakeCreateProductUseCase) Handle(_ context.Context, received command.CreateProductCommand) (*command.CreateProductResult, error) {
	f.calls = append(f.calls, received)
	if f.err != nil {
		return nil, f.err
	}
	return &f.result, nil
}

func TestProductHTTPHandler_Create(t *testing.T) {
	useCase := &fakeCreateProductUseCase{result: aCreateProductResult()}
	router := gin.New()
	router.POST("/products", NewProductHTTPHandler(useCase).Create)

	tests := []struct {
		name     string
		body     string
		wantCode int
		wantBody string
	}{
		{
			name:     "valid payload",
			body:     `{"description":"keyboard","price":49.9}`,
			wantCode: http.StatusCreated,
			wantBody: `{"id":"` + PRODUCT_ID + `"}`,
		},
		{
			name:     "malformed json",
			body:     `{"description":`,
			wantCode: http.StatusBadRequest,
			wantBody: `{"error":"invalid request body"}`,
		},
	}

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			request := httptest.NewRequest(http.MethodPost, "/products", strings.NewReader(test.body))
			request.Header.Set("Content-Type", "application/json")
			recorder := httptest.NewRecorder()

			router.ServeHTTP(recorder, request)

			if recorder.Code != test.wantCode {
				t.Errorf("POST /products with %s: status = %d, want %d", test.body, recorder.Code, test.wantCode)
			}
			if got := strings.TrimSpace(recorder.Body.String()); got != test.wantBody {
				t.Errorf("POST /products with %s: body = %s, want %s", test.body, got, test.wantBody)
			}
		})
	}
}

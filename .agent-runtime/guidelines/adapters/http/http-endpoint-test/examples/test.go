package http

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"

	"project/internal/adapters/http/response"
	"project/internal/application/product/command"

	"github.com/gin-gonic/gin"
)

func TestMain(m *testing.M) {
	gin.SetMode(gin.TestMode)
	os.Exit(m.Run())
}

type fakeCreateProductUseCase struct {
	result *command.CreateProductResult
	err    error
	calls  []command.CreateProductCommand
}

func (f *fakeCreateProductUseCase) Handle(_ context.Context, received command.CreateProductCommand) (*command.CreateProductResult, error) {
	f.calls = append(f.calls, received)
	return f.result, f.err
}

func TestProductHTTPHandler_Create(t *testing.T) {
	useCase := &fakeCreateProductUseCase{result: aCreateProductResult()}
	router := NewRouter(useCase)

	tests := []struct {
		name     string
		body     string
		wantCode int
	}{
		{name: "valid payload", body: aCreateProductPayload(), wantCode: http.StatusCreated},
		{name: "malformed json", body: `{"owner_id":`, wantCode: http.StatusBadRequest},
	}

	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			request := httptest.NewRequest(http.MethodPost, "/products", strings.NewReader(test.body))
			request.Header.Set("Content-Type", "application/json")
			recorder := httptest.NewRecorder()

			router.ServeHTTP(recorder, request)

			if recorder.Code != test.wantCode {
				t.Fatalf("POST /products with %s: status = %d, want %d", test.body, recorder.Code, test.wantCode)
			}
			if test.wantCode != http.StatusCreated {
				return
			}
			var got response.CreateProductResponse
			if err := json.Unmarshal(recorder.Body.Bytes(), &got); err != nil {
				t.Fatalf("Unmarshal(body) error = %v, want nil", err)
			}
			if got.ID != PRODUCT_ID || got.OwnerID != OWNER_ID {
				t.Errorf("POST /products response = %+v, want ID %s and OwnerID %s", got, PRODUCT_ID, OWNER_ID)
			}
		})
	}
}

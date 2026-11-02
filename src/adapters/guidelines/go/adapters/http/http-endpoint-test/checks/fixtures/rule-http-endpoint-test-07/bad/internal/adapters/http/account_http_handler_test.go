package http

import (
	"net/http/httptest"
	"testing"
)

func TestAccount(t *testing.T) {
	recorder := httptest.NewRecorder()
	router.ServeHTTP(recorder, request)
}


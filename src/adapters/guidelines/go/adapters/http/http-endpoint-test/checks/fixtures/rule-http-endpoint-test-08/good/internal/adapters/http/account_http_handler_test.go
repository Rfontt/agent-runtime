package http

import (
	"encoding/json"
	"net/http/httptest"
	"testing"
)

func TestAccount(t *testing.T) {
	recorder := httptest.NewRecorder()
	var response CreateAccountResponse
	if err := json.Unmarshal(recorder.Body.Bytes(), &response); err != nil {
		t.Fatal(err)
	}
}


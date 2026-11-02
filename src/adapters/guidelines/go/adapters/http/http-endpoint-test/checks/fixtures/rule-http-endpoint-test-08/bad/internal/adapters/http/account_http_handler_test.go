package http

import (
	"net/http/httptest"
	"reflect"
	"testing"
)

func TestAccount(t *testing.T) {
	recorder := httptest.NewRecorder()
	if !reflect.DeepEqual(recorder.Result(), wantResponse) {
		t.Fatal("wrong response")
	}
}


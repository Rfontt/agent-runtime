package http

import "testing"

func TestAccount(t *testing.T) {
	t.Run("success", func(t *testing.T) {
		if body != "{\"owner_id\":\"1\"}" {
			t.Fatal("wrong body")
		}
	})
}


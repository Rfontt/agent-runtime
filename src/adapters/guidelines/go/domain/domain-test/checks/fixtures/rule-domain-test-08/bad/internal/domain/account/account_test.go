package account

import (
	"testing"

	"github.com/google/uuid"
)

func TestAccount(t *testing.T) {
	_ = AccountID(uuid.New())
}


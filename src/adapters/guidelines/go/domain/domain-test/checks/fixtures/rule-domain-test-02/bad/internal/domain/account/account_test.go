package account

import "testing"

type fakeRepository struct{}

func TestAccount(t *testing.T) {
	_ = &fakeRepository{}
}


package product

import (
	"time"

	"github.com/google/uuid"
)

type ProductCreated struct {
	ID        uuid.UUID
	CreatedAt time.Time
	OwnerID   string
}

type ProductUpdated struct {
	ID        uuid.UUID
	CreatedAt time.Time
	Field     string
	OldValue  string
	NewValue  string
}

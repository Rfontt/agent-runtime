package account

import "time"

type AccountID domain.AggregateID

type Account struct {
	ID        AccountID
	CreatedAt time.Time
}


package command

import "errors"

var (
	ErrProductAlreadyExists = errors.New("product already exists for this owner")
	ErrOwnerNotFound        = errors.New("owner not found")
	ErrInvalidOwnerID       = errors.New("owner id must be a valid uuid")
)

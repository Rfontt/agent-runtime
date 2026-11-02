package handler

import (
	"errors"
	"net/http"
)

func mapError(err error) (int, string) {
	switch {
	case errors.Is(err, ErrConflict):
		return http.StatusConflict, err.Error()
	case errors.Is(err, ErrConflict):
		return http.StatusBadRequest, err.Error()
	default:
		return http.StatusInternalServerError, "internal server error"
	}
}


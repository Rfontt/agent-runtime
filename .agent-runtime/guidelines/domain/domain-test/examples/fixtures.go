package product

const (
	PRODUCT_ID       = "550e8400-e29b-41d4-a716-446655440001"
	OTHER_PRODUCT_ID = "550e8400-e29b-41d4-a716-446655440002"
)

func aProduct() Product {
	return Product{
		ID:          AggregateID(PRODUCT_ID),
		Description: "keyboard",
		Price:       49.90,
	}
}

func anArchivedProduct() Product {
	product, err := NewProduct(AggregateID(OTHER_PRODUCT_ID), "monitor", 899.00)
	if err != nil {
		panic("the archived fixture must be valid: " + err.Error())
	}
	return *product
}

func aProductID() AggregateID {
	return AggregateID(PRODUCT_ID)
}

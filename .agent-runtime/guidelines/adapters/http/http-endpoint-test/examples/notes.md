# example notes

The example is one complete HTTP adapter test file. It uses the real Gin router, doubles the
inner use case, drives requests through `ServeHTTP`, and asserts the exact status and error
envelope. `PRODUCT_ID` and `aCreateProductResult` come from the package fixture file.

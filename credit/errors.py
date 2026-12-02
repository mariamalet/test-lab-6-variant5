class CreditServiceUnavailableError(RuntimeError):
    pass


class InvalidCreditResponseError(CreditServiceUnavailableError):
    pass

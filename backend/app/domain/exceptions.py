"""Domain exceptions.

Every business rule violation raises a subclass of :class:`DomainError` carrying a
stable machine-readable ``code``. The API layer maps these codes to HTTP statuses
in a single place, so the domain never knows about HTTP.
"""


class DomainError(Exception):
    code: str = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidSymbolError(DomainError):
    code = "INVALID_SYMBOL"


class UnsupportedCurrencyError(DomainError):
    code = "UNSUPPORTED_CURRENCY"


class MixedCurrencyError(DomainError):
    code = "MIXED_CURRENCY"


class InvalidAmountError(DomainError):
    code = "INVALID_AMOUNT"


class InvalidQuantityError(DomainError):
    code = "INVALID_QUANTITY"


class InvalidPortfolioError(DomainError):
    code = "INVALID_PORTFOLIO"


class InvalidAllocationError(DomainError):
    code = "INVALID_ALLOCATION"


class AllocationNotDefinedError(DomainError):
    code = "ALLOCATION_NOT_DEFINED"


class PriceUnavailableError(DomainError):
    code = "PRICE_UNAVAILABLE"


class StalePriceError(DomainError):
    code = "STALE_PRICE"


class InvalidPriceSnapshotError(DomainError):
    code = "INVALID_PRICE_SNAPSHOT"


class InvalidPriceError(DomainError):
    code = "INVALID_PRICE"

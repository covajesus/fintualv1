class ApplicationError(Exception):
    code: str = "APPLICATION_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class PortfolioNotFoundError(ApplicationError):
    code = "PORTFOLIO_NOT_FOUND"

    def __init__(self, portfolio_id: str) -> None:
        super().__init__(f"Portfolio {portfolio_id} does not exist")

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import upsert_holding_uc
from app.api.schemas import ErrorResponse, PortfolioResponse, UpsertHoldingRequest
from app.application.use_cases.upsert_holding import UpsertHolding, UpsertHoldingCommand

router = APIRouter(prefix="/portfolios", tags=["holdings"])


@router.put(
    "/{portfolio_id}/holdings/{symbol}",
    response_model=PortfolioResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def upsert_holding(
    portfolio_id: str,
    symbol: str,
    body: UpsertHoldingRequest,
    use_case: Annotated[UpsertHolding, Depends(upsert_holding_uc)],
) -> PortfolioResponse:
    """Set the absolute quantity of a position (0 removes it). Demo/initial positions."""
    portfolio = use_case.execute(
        UpsertHoldingCommand(
            portfolio_id=portfolio_id,
            symbol=symbol,
            quantity=body.quantity,
            currency=body.currency,
        )
    )
    return PortfolioResponse.from_domain(portfolio)

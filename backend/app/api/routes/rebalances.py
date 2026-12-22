from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import calculate_rebalance_uc
from app.api.schemas import CalculateRebalanceRequest, ErrorResponse, RebalanceResponse
from app.application.use_cases.calculate_rebalance import (
    CalculateRebalance,
    CalculateRebalanceCommand,
)

router = APIRouter(prefix="/portfolios", tags=["rebalances"])


@router.post(
    "/{portfolio_id}/rebalances/calculate",
    response_model=RebalanceResponse,
    responses={
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "No allocation, or price missing/stale"},
        422: {"model": ErrorResponse, "description": "Invalid input or corrupt price data"},
    },
)
def calculate_rebalance(
    portfolio_id: str,
    body: CalculateRebalanceRequest,
    use_case: Annotated[CalculateRebalance, Depends(calculate_rebalance_uc)],
) -> RebalanceResponse:
    """Compute (never execute or persist) the orders that bring the portfolio to target."""
    result = use_case.execute(
        CalculateRebalanceCommand(
            portfolio_id=portfolio_id, mode=body.mode, cash_to_invest=body.cash_to_invest
        )
    )
    return RebalanceResponse.from_result(result)

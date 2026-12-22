from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import set_allocation_uc
from app.api.schemas import ErrorResponse, PortfolioResponse, SetAllocationRequest
from app.application.use_cases.set_allocation import SetAllocation, SetAllocationCommand

router = APIRouter(prefix="/portfolios", tags=["allocations"])


@router.put(
    "/{portfolio_id}/allocation",
    response_model=PortfolioResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def set_allocation(
    portfolio_id: str,
    body: SetAllocationRequest,
    use_case: Annotated[SetAllocation, Depends(set_allocation_uc)],
) -> PortfolioResponse:
    """Replace the whole target allocation. Percentages must sum to 100."""
    portfolio = use_case.execute(
        SetAllocationCommand(
            portfolio_id=portfolio_id,
            allocations=[(item.symbol, item.percentage) for item in body.allocations],
        )
    )
    return PortfolioResponse.from_domain(portfolio)

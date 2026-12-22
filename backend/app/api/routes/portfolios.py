from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    create_portfolio_uc,
    deposit_cash_uc,
    get_portfolio_uc,
    list_portfolios_uc,
)
from app.api.schemas import (
    CreatePortfolioRequest,
    DepositRequest,
    ErrorResponse,
    PortfolioResponse,
)
from app.application.use_cases.create_portfolio import CreatePortfolio, CreatePortfolioCommand
from app.application.use_cases.deposit_cash import DepositCash, DepositCashCommand
from app.application.use_cases.queries import GetPortfolio, ListPortfolios

router = APIRouter(prefix="/portfolios", tags=["portfolios"])
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse}}
INVALID: dict[int | str, dict[str, Any]] = {422: {"model": ErrorResponse}}


@router.post(
    "", status_code=status.HTTP_201_CREATED, response_model=PortfolioResponse, responses=INVALID
)
def create_portfolio(
    body: CreatePortfolioRequest, use_case: Annotated[CreatePortfolio, Depends(create_portfolio_uc)]
) -> PortfolioResponse:
    portfolio = use_case.execute(
        CreatePortfolioCommand(name=body.name, currency=body.currency, share_mode=body.share_mode)
    )
    return PortfolioResponse.from_domain(portfolio)


@router.get("", response_model=list[PortfolioResponse])
def list_portfolios(
    use_case: Annotated[ListPortfolios, Depends(list_portfolios_uc)],
) -> list[PortfolioResponse]:
    return [PortfolioResponse.from_domain(p) for p in use_case.execute()]


@router.get("/{portfolio_id}", response_model=PortfolioResponse, responses=NOT_FOUND)
def get_portfolio(
    portfolio_id: str, use_case: Annotated[GetPortfolio, Depends(get_portfolio_uc)]
) -> PortfolioResponse:
    return PortfolioResponse.from_domain(use_case.execute(portfolio_id))


@router.post(
    "/{portfolio_id}/deposits",
    response_model=PortfolioResponse,
    responses={**NOT_FOUND, **INVALID},
)
def deposit(
    portfolio_id: str,
    body: DepositRequest,
    use_case: Annotated[DepositCash, Depends(deposit_cash_uc)],
) -> PortfolioResponse:
    portfolio = use_case.execute(
        DepositCashCommand(portfolio_id=portfolio_id, amount=body.amount, currency=body.currency)
    )
    return PortfolioResponse.from_domain(portfolio)

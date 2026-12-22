"""Pydantic v2 DTOs. Money, prices, quantities and percentages travel as decimal
strings: JSON numbers are binary floats and would lose cents."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, PlainSerializer

from app.application.use_cases.calculate_rebalance import PositionValuation, RebalanceResult
from app.domain.portfolio import Portfolio
from app.domain.rebalance_plan import (
    OrderReason,
    OrderSide,
    RebalanceMode,
    RebalanceOrder,
    RebalanceWarning,
    ShareMode,
    SkippedSymbol,
    SkipReason,
    WarningCode,
)


def _reject_float(value: Any) -> Any:
    if isinstance(value, float):
        raise ValueError('decimal values must be sent as strings, e.g. "1000.00"')
    return value


def plain_decimal(value: Decimal) -> str:
    """``Decimal('6.00000000')`` -> ``"6"``; never scientific notation."""
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


DecimalInput = Annotated[Decimal, BeforeValidator(_reject_float)]
MoneyStr = Annotated[Decimal, PlainSerializer(lambda d: f"{d:.2f}", return_type=str)]
PlainDecimalStr = Annotated[Decimal, PlainSerializer(plain_decimal, return_type=str)]


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


# ---------------------------------------------------------------- requests


class CreatePortfolioRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"name": "Growth", "currency": "USD", "share_mode": "FRACTIONAL"}]
        }
    )

    name: str = Field(min_length=1, max_length=100)
    currency: str = Field(min_length=3, max_length=3)
    share_mode: ShareMode = ShareMode.FRACTIONAL


class AllocationItem(BaseModel):
    symbol: str = Field(min_length=1, max_length=12)
    percentage: DecimalInput = Field(ge=0, le=100)


class SetAllocationRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "allocations": [
                        {"symbol": "META", "percentage": "40"},
                        {"symbol": "AAPL", "percentage": "60"},
                    ]
                }
            ]
        }
    )

    allocations: list[AllocationItem] = Field(min_length=1)


class DepositRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"amount": "1000.00", "currency": "USD"}]}
    )

    amount: DecimalInput = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


class UpsertHoldingRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"quantity": "6", "currency": "USD"}]}
    )

    quantity: DecimalInput = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)


class CalculateRebalanceRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"mode": "FULL", "cash_to_invest": "0.00"}]}
    )

    mode: RebalanceMode = RebalanceMode.FULL
    cash_to_invest: DecimalInput | None = Field(default=None, ge=0)


# --------------------------------------------------------------- responses


class AllocationEntry(BaseModel):
    symbol: str
    percentage: PlainDecimalStr


class HoldingEntry(BaseModel):
    symbol: str
    quantity: PlainDecimalStr
    asset_class: str


class PortfolioResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "0f8fad5b-d9cb-469f-a165-70867728950e",
                    "name": "Growth",
                    "currency": "USD",
                    "share_mode": "FRACTIONAL",
                    "cash": "1000.00",
                    "allocation": [
                        {"symbol": "AAPL", "percentage": "60"},
                        {"symbol": "META", "percentage": "40"},
                    ],
                    "allocation_version": 1,
                    "holdings": [],
                }
            ]
        }
    )

    id: str
    name: str
    currency: str
    share_mode: ShareMode
    cash: MoneyStr
    allocation: list[AllocationEntry] | None
    allocation_version: int
    holdings: list[HoldingEntry]

    @classmethod
    def from_domain(cls, portfolio: Portfolio) -> "PortfolioResponse":
        allocation = (
            [
                AllocationEntry(symbol=str(s), percentage=pct.value)
                for s, pct in sorted(portfolio.allocation.targets.items())
            ]
            if portfolio.allocation
            else None
        )
        return cls(
            id=portfolio.id,
            name=portfolio.name,
            currency=portfolio.currency,
            share_mode=portfolio.share_mode,
            cash=portfolio.cash.amount,
            allocation=allocation,
            allocation_version=portfolio.allocation_version,
            holdings=[
                HoldingEntry(symbol=str(s), quantity=h.quantity, asset_class=h.asset.asset_class)
                for s, h in sorted(portfolio.holdings.items())
            ],
        )


class OrderResponse(BaseModel):
    symbol: str
    side: OrderSide
    quantity: PlainDecimalStr
    amount: MoneyStr
    price: PlainDecimalStr
    current_weight_pct: PlainDecimalStr
    target_weight_pct: PlainDecimalStr
    reason: OrderReason

    @classmethod
    def from_domain(cls, order: RebalanceOrder) -> "OrderResponse":
        return cls(
            symbol=str(order.symbol),
            side=order.side,
            quantity=order.quantity,
            amount=order.amount.amount,
            price=order.price,
            current_weight_pct=order.current_weight_pct,
            target_weight_pct=order.target_weight_pct,
            reason=order.reason,
        )


class WarningResponse(BaseModel):
    code: WarningCode
    symbol: str | None
    message: str

    @classmethod
    def from_domain(cls, warning: RebalanceWarning) -> "WarningResponse":
        symbol = str(warning.symbol) if warning.symbol else None
        return cls(code=warning.code, symbol=symbol, message=warning.message)


class SkippedResponse(BaseModel):
    symbol: str
    reason: SkipReason
    diff_amount: MoneyStr

    @classmethod
    def from_domain(cls, skipped: SkippedSymbol) -> "SkippedResponse":
        return cls(
            symbol=str(skipped.symbol),
            reason=skipped.reason,
            diff_amount=skipped.diff_amount.amount,
        )


class PositionResponse(BaseModel):
    symbol: str
    quantity: PlainDecimalStr
    price: PlainDecimalStr
    value: MoneyStr
    current_weight_pct: PlainDecimalStr
    target_weight_pct: PlainDecimalStr

    @classmethod
    def from_domain(cls, position: PositionValuation) -> "PositionResponse":
        return cls(
            symbol=str(position.symbol),
            quantity=position.quantity,
            price=position.price,
            value=position.value.amount,
            current_weight_pct=position.current_weight_pct,
            target_weight_pct=position.target_weight_pct,
        )


class RebalanceResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "mode": "FULL",
                    "share_mode": "FRACTIONAL",
                    "currency": "USD",
                    "cash_before": "1000.00",
                    "cash_to_invest": "0.00",
                    "unallocated_cash": "0.00",
                    "total_value": "1000.00",
                    "calculated_at": "2026-12-21T15:00:00Z",
                    "expires_at": "2026-12-21T15:15:00Z",
                    "orders": [
                        {
                            "symbol": "META",
                            "side": "BUY",
                            "quantity": "1.14285714",
                            "amount": "400.00",
                            "price": "350",
                            "current_weight_pct": "0",
                            "target_weight_pct": "40",
                            "reason": "NEW_POSITION",
                        }
                    ],
                    "warnings": [],
                    "skipped": [],
                    "positions": [],
                }
            ]
        }
    )

    mode: RebalanceMode
    share_mode: ShareMode
    currency: str
    cash_before: MoneyStr
    cash_to_invest: MoneyStr
    unallocated_cash: MoneyStr
    total_value: MoneyStr
    calculated_at: datetime
    expires_at: datetime
    orders: list[OrderResponse]
    warnings: list[WarningResponse]
    skipped: list[SkippedResponse]
    positions: list[PositionResponse]

    @classmethod
    def from_result(cls, result: RebalanceResult) -> "RebalanceResponse":
        plan = result.plan
        return cls(
            mode=plan.mode,
            share_mode=plan.share_mode,
            currency=plan.currency,
            cash_before=plan.cash_before.amount,
            cash_to_invest=plan.cash_to_invest.amount,
            unallocated_cash=plan.unallocated_cash.amount,
            total_value=result.total_value.amount,
            calculated_at=plan.calculated_at,
            expires_at=plan.expires_at,
            orders=[OrderResponse.from_domain(o) for o in plan.orders],
            warnings=[WarningResponse.from_domain(w) for w in plan.warnings],
            skipped=[SkippedResponse.from_domain(s) for s in plan.skipped],
            positions=[PositionResponse.from_domain(p) for p in result.positions],
        )

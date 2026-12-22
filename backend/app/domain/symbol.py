import re
from dataclasses import dataclass

from app.domain.exceptions import InvalidSymbolError

_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9.\-]{1,12}$")


@dataclass(frozen=True, slots=True, order=True)
class Symbol:
    """Ticker symbol, normalized to trimmed uppercase (``" brk.b "`` -> ``"BRK.B"``)."""

    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise InvalidSymbolError("Symbol must be a string")
        normalized = self.value.strip().upper()
        if not _SYMBOL_PATTERN.fullmatch(normalized):
            raise InvalidSymbolError(f"Invalid symbol: {self.value!r}")
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value

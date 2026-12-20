from abc import ABC, abstractmethod
from decimal import Decimal


class CurrencyRateError(Exception):
    pass


class UnsupportedCurrencyError(CurrencyRateError):
    pass


class CurrencyRateAdapter(ABC):
    @abstractmethod
    async def get_rate_to_rub(self, currency: str) -> Decimal:
        pass

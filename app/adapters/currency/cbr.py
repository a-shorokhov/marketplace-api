from decimal import Decimal

import httpx

from adapters.currency.base import (
    CurrencyRateAdapter,
    CurrencyRateError,
    UnsupportedCurrencyError,
)


class CBRCurrencyAdapter(CurrencyRateAdapter):
    def __init__(self, api_url: str, timeout: int = 5):
        self.api_url = api_url
        self.client = httpx.Client(timeout=timeout)

    def get_rate_to_rub(self, currency: str) -> Decimal:
        code = currency.upper()
        if code == "RUB":
            return Decimal("1")

        try:
            response = self.client.get(self.api_url)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise CurrencyRateError("Не удалось получить курсы валют ЦБ РФ") from error

        valutes = payload.get("Valute")
        if not isinstance(valutes, dict):
            raise CurrencyRateError("Некорректный ответ сервиса курсов валют")

        item = valutes.get(code)
        if not isinstance(item, dict):
            raise UnsupportedCurrencyError(f"Валюта {code} не поддерживается")

        try:
            value = Decimal(str(item["Value"]))
            nominal = Decimal(str(item["Nominal"]))
            if value <= 0 or nominal <= 0:
                raise ValueError("Invalid rate")
        except (KeyError, ValueError, ArithmeticError) as error:
            raise CurrencyRateError("Некорректное значение курса валюты") from error

        return value / nominal

    def close(self) -> None:
        self.client.close()

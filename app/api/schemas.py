from decimal import Decimal

from pydantic import BaseModel, field_serializer


class PriceTickOut(BaseModel):
    ticker: str
    price: Decimal
    ts: int

    @field_serializer("price")
    def serialize_price(self, value: Decimal) -> str:
        return format(value, "f")


class ErrorBody(BaseModel):
    code: str
    message: str

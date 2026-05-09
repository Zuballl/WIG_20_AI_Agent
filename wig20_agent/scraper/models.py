from pydantic import BaseModel, Field


class QuoteRecord(BaseModel):
    symbol: str = Field(min_length=1)
    price: float = Field(gt=0)
    market_cap: int = Field(gt=0)

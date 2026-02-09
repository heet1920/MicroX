from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    LIMIT = "LIMIT"
    MARKET = "MARKET"


@dataclass(frozen=True)
class Order:
    order_id: int
    side: Side
    qty: int
    order_type: OrderType
    price: Optional[float] = None  # only for LIMIT orders


@dataclass(frozen=True)
class Trade:
    trade_id: int
    price: float
    qty: int
    maker_order_id: int
    taker_order_id: int

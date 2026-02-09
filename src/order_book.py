from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional, Tuple

from models import Order, OrderType, Side, Trade


@dataclass
class BookSnapshot:
    best_bid: Optional[float]
    best_ask: Optional[float]
    bid_size: int
    ask_size: int


class OrderBook:
    """
    Simple price-time priority (FIFO) limit order book.

    - Bids: highest price first
    - Asks: lowest price first
    - Each price level keeps FIFO queue of orders
    """

    def __init__(self) -> None:
        self.bids: Dict[float, Deque[Tuple[int, int]]] = {}  # price -> queue of (order_id, remaining_qty)
        self.asks: Dict[float, Deque[Tuple[int, int]]] = {}
        self._trade_id = 0

    def best_bid(self) -> Optional[float]:
        return max(self.bids.keys()) if self.bids else None

    def best_ask(self) -> Optional[float]:
        return min(self.asks.keys()) if self.asks else None

    def snapshot(self) -> BookSnapshot:
        bb = self.best_bid()
        ba = self.best_ask()
        bid_size = sum(q for lvl in self.bids.values() for _, q in lvl)
        ask_size = sum(q for lvl in self.asks.values() for _, q in lvl)
        return BookSnapshot(best_bid=bb, best_ask=ba, bid_size=bid_size, ask_size=ask_size)
    
    def mid_price(self) -> Optional[float]:
        bb = self.best_bid()
        ba = self.best_ask()
        if bb is None or ba is None:
            return None
        return (bb + ba) / 2.0

    def spread(self) -> Optional[float]:
        bb = self.best_bid()
        ba = self.best_ask()
        if bb is None or ba is None:
            return None
        return ba - bb


    def add_order(self, order: Order) -> List[Trade]:
        if order.qty <= 0:
            raise ValueError("qty must be positive")

        if order.order_type == OrderType.MARKET:
            return self._execute_market(order)

        if order.price is None:
            raise ValueError("limit order must have a price")
        return self._execute_limit(order)

    def _execute_market(self, order: Order) -> List[Trade]:
        trades: List[Trade] = []
        remaining = order.qty

        if order.side == Side.BUY:
            while remaining > 0 and self.asks:
                best_price = self.best_ask()
                assert best_price is not None
                remaining, new_trades = self._consume_level(
                    book_side=self.asks,
                    price=best_price,
                    remaining=remaining,
                    taker_order_id=order.order_id,
                )
                trades.extend(new_trades)
        else:
            while remaining > 0 and self.bids:
                best_price = self.best_bid()
                assert best_price is not None
                remaining, new_trades = self._consume_level(
                    book_side=self.bids,
                    price=best_price,
                    remaining=remaining,
                    taker_order_id=order.order_id,
                )
                trades.extend(new_trades)

        return trades

    def _execute_limit(self, order: Order) -> List[Trade]:
        trades: List[Trade] = []
        remaining = order.qty
        price = float(order.price)

        if order.side == Side.BUY:
            while remaining > 0 and self.asks:
                best_ask = self.best_ask()
                assert best_ask is not None
                if best_ask > price:
                    break
                remaining, new_trades = self._consume_level(
                    book_side=self.asks,
                    price=best_ask,
                    remaining=remaining,
                    taker_order_id=order.order_id,
                )
                trades.extend(new_trades)

            if remaining > 0:
                self._rest(order_id=order.order_id, side=Side.BUY, price=price, qty=remaining)

        else:
            while remaining > 0 and self.bids:
                best_bid = self.best_bid()
                assert best_bid is not None
                if best_bid < price:
                    break
                remaining, new_trades = self._consume_level(
                    book_side=self.bids,
                    price=best_bid,
                    remaining=remaining,
                    taker_order_id=order.order_id,
                )
                trades.extend(new_trades)

            if remaining > 0:
                self._rest(order_id=order.order_id, side=Side.SELL, price=price, qty=remaining)

        return trades

    def _rest(self, order_id: int, side: Side, price: float, qty: int) -> None:
        book = self.bids if side == Side.BUY else self.asks
        if price not in book:
            book[price] = deque()
        book[price].append((order_id, qty))

    def _consume_level(
        self,
        book_side: Dict[float, Deque[Tuple[int, int]]],
        price: float,
        remaining: int,
        taker_order_id: int,
    ) -> Tuple[int, List[Trade]]:
        level = book_side[price]
        trades: List[Trade] = []

        while remaining > 0 and level:
            maker_order_id, maker_qty = level[0]
            traded_qty = min(remaining, maker_qty)

            remaining -= traded_qty
            maker_qty -= traded_qty

            self._trade_id += 1
            trades.append(
                Trade(
                    trade_id=self._trade_id,
                    price=price,
                    qty=traded_qty,
                    maker_order_id=maker_order_id,
                    taker_order_id=taker_order_id,
                )
            )

            if maker_qty == 0:
                level.popleft()
            else:
                level[0] = (maker_order_id, maker_qty)

        if not level:
            del book_side[price]

        return remaining, trades

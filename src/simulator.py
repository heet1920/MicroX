from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional

import numpy as np

from models import Order, OrderType, Side, Trade
from order_book import OrderBook


@dataclass
class SimResult:
    mid_prices: List[float]
    equity: List[float]
    inventory: List[int]
    cash: List[float]
    spreads: List[float]


class Simulator:
    def __init__(
        self,
        steps: int = 300,
        seed: int = 42,
        base_qty: int = 10,
        taker_prob: float = 0.65,
    ) -> None:
        self.steps = steps
        self.rng = np.random.default_rng(seed)
        self.base_qty = base_qty
        self.taker_prob = taker_prob  # probability the "market" sends a market order

        self._next_order_id = 1000

    def _oid(self) -> int:
        self._next_order_id += 1
        return self._next_order_id

    def seed_book(self, ob: OrderBook, mid: float = 100.0) -> None:
        # Provide initial liquidity so mid/spread exist
        ob.add_order(Order(order_id=self._oid(), side=Side.BUY, qty=200, order_type=OrderType.LIMIT, price=mid - 1.0))
        ob.add_order(Order(order_id=self._oid(), side=Side.SELL, qty=200, order_type=OrderType.LIMIT, price=mid + 1.0))

    def run(
        self,
        ob: OrderBook,
        strategy,
        start_cash: float = 0.0,
    ) -> SimResult:
        cash = start_cash
        inv = 0

        mid_prices: List[float] = []
        equity: List[float] = []
        inventory: List[int] = []
        cash_hist: List[float] = []
        spreads: List[float] = []

        for t in range(self.steps):
            # 1) Strategy places orders (can be LIMIT quotes + occasional MARKET unwind)
            orders = strategy.on_step(t, ob, self._oid)
            for o in orders:
                trades = ob.add_order(o)

                # If strategy sends a MARKET order, it is the taker. 
                if o.order_type == OrderType.MARKET:
                    for tr in trades:
                        # taker side is the order side
                        if o.side == Side.BUY:
                            cash -= tr.price * tr.qty
                            inv += tr.qty
                        else:
                            cash += tr.price * tr.qty
                            inv -= tr.qty

                
            # 2) Market sends random order flow (market orders)
            if self.rng.random() < self.taker_prob:
                side = Side.BUY if self.rng.random() < 0.5 else Side.SELL
                qty = max(1, int(self.base_qty * (0.5 + self.rng.random())))
                market_order = Order(order_id=self._oid(), side=side, qty=qty, order_type=OrderType.MARKET)
                trades = ob.add_order(market_order)

                cash, inv = strategy.on_trades(trades, cash, inv)

            # 3) Record metrics
            mp = ob.mid_price()
            sp = ob.spread()
            if mp is None or sp is None:
                continue

            mid_prices.append(mp)
            spreads.append(sp)
            inventory.append(inv)
            cash_hist.append(cash)
            equity.append(cash + inv * mp)

        return SimResult(mid_prices=mid_prices, equity=equity, inventory=inventory, cash=cash_hist, spreads=spreads)

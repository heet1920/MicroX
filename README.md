# MicroX — Market Microstructure & Trading Simulator

**Author**: Heet Shah
**language**: Python

MicroX is a financial simulation created in Python that simulates market exchanges for limit ordering, execution of orders on a limit order book, and the behaviour of market maker strategies given an actual limit order book.

MicroX can demonstrate execution and transaction risk by explicitly modelling the **bid-ask spread, execution risk, transaction costs and inventory flow** associated with an actual limit order book versus a theoretical secondary market.

## Features
- Limit order book with **price-time (FIFO) priority**
- Support for **limit orders** and **market orders**
- Trade matching with **partial fills**
- Market-making strategy with:
  - Inventory-aware quoting
  - Dynamic spread adjustment
  - Transaction costs
- Real-time tracking of:
  - Cash
  - Inventory
  - Equity (PnL)
- Diagnostic plots for performance analysis

## Results (Example Simulation Run)

The above graphs result from starting a seeded run to perform the market-making strategy under a random order flow and executing the risk involved in making an individual trade. 




 
### Equity Curve (PnL)

This is a display of the cumulative profit during the period of the test, including transaction expenses as well as inventory exposure.

![Equity Curve](equity_curve.png)




### Inventory Over Time

Tracks the strategy’s inventory position, highlighting inventory risk
and the effectiveness of inventory-aware quoting.

![Inventory](inventory.png)




### Bid–Ask Spread Over Time
Demonstrates how the spread evolves based on order book conditions and
dynamic quoting behavior.

![Spread](spread.png)



### PnL Attribution (Cash vs Inventory Value)
Decomposes total PnL into cash holdings and inventory mark-to-market
value.

![PnL Attribution](pnl_attribution.png)
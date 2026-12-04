# LadinoBot

[![Package version](https://img.shields.io/github/release/landim32/LadinoBot.svg?style=flat-square)](https://github.com/landim32/LadinoBot/releases)
[![GitHub license](https://img.shields.io/github/license/landim32/LadinoBot.svg)](https://github.com/landim32/LadinoBot/blob/master/LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/landim32/LadinoBot.svg?style=social)](https://github.com/landim32/LadinoBot/stargazers)
[![GitHub watchers](https://img.shields.io/github/watchers/landim32/LadinoBot.svg?style=social)](https://github.com/landim32/LadinoBot/watchers)
[![GitHub issues](https://img.shields.io/github/issues/landim32/LadinoBot.svg?style=social)](https://github.com/landim32/LadinoBot/issues)
![GitHub forks](https://img.shields.io/github/forks/landim32/LadinoBot.svg?style=social)

**LadinoBot** [http://emagine.com.br/LadinoBot](http://emagine.com.br/LadinoBot) is an **Expert Advisor** Expert Advisor **Metatrader 5**. 
With it you can have a tool working for you. The robot works with various strategies and can combine different chart times. Different objectives can be used, and the exit strategies of the operation can be modified according to the evolution of the objectives.

## Downloads

- [Click here](https://github.com/landim32/LadinoBot/releases/latest/download/LadinoBot.ex5) to download [LadinoBot 1.02](https://github.com/landim32/LadinoBot/releases/latest/download/LadinoBot.ex5)

## Video

Below is a video with the January 2020 operations, where a **profit of R$ 2,435** was obtained by trading **10 mini-contracts**.
[![Watch the video](https://img.youtube.com/vi/HtU_yZhYQls/maxresdefault.jpg)](https://youtu.be/HtU_yZhYQls)

## Parameters

### Working Hours

- **Start Time** - Operations starting date;
- **Closing Time** - From this time on, new operations are not opened. Current open positions remain open.
- **Exit Time** - All operations that are still open will be closed at market price;

### Basic Operations manual

- **Operation type** - Type of operations supported. Available options are:
- **Buy and Sell** - The robot operates both buy and sell;
- **Only Buy** - Open only buy operations;
- **Only Sell** - Open only sell operations;
- **Asset type** - Type of asset to be traded. This field will influence the value of the brokerage to be accounted for. Below are the options:
- **Index** - Brokerage shall be charged per negotiated contract;
- **Stock** - Brokerage shall be charged per trade, regardless of the volume traded;
- **Risk Management** - Modified risk management. The options are:
- **Normal** - Normal risk, nothing different;
- **Progressive** - In progressive risk, the robot uses profit achieved to increase Stop Loss;
- **Input Condition** - Condition for entry into operation:
- **Thread/MM T1 (Tick)** - when Candle crosses the moving average in the main graphic time T1, not waiting for Candle to close;
- **Thread/MM T2 (Tick)** - When Candle crosses the moving average in T2 chart time, not waiting for Candle to close;
- **Thread/MM T3 (Tick)** - When Candle crosses the moving average in time graph T3, not waiting for Candle to close;
- **Thread/MM T1 (Close)** - When Candle crosses the moving average in main graphic time T1, it runs when Candle closes;
- **Thread/MM T2 (Close)** - When Candle crosses the moving average in graphical time T2, it runs when Candle closes;
- **Thread/MM T3 (Close)** - When Candle crosses the moving average in graphical time T3, it runs when Candle closes;
- **Only Trend T1** - Active when the main graphic time T1 displays flashing tops and backgrounds;

- **Value per point** - Financial value per point earned or lost;

### Financial Options

- **Brokerage value** - Value of the brokerage fee. How to account depends on the option **Asset Type**;
- ***Daily Max Gain** - Maximum daily financial gain. When the limit is reached, the system closes for new trades;
- **Daily Max Loss** - Maximum daily financial loss, entered as a **negative** number (default `-30`).
  Checked against the day's realised result **plus** the P&L of open positions, so a losing trade
  counts before it is closed. When the limit is reached the EA logs once, stops opening new
  trades for the rest of the day, and resets at the next session. A value of `0` or positive
  means *no limit*;
- ***Operation Max Gain** - When the financial limit is reached, the transaction is completed;
- **Max spread** (default `0` = off) - Reject an entry when the spread, in points, exceeds
  this value. Cheap insurance on WIN, whose tick is 5 points (R$1.00 per contract) and whose
  spread widens around the open.

### Risk controls added after the audit

These are the controls the audit found missing. **All default to off**, so an existing
configuration behaves exactly as before — but read this section, because off-by-default means
the protections do not protect you unless you turn them on.

- **Risk per trade** (`RiscoPorTrade`, default `0` = off) - Percent of **account equity** to risk
  on one entry. When set, the position is sized from the stop distance, and the allowed size
  becomes the smallest of: what you configured, what risks that percent, and what risks the
  **remaining** daily-loss budget. That last term is the one that matters: without it, a single
  trade can consume the whole day's allowance.
- **Max spread** (`MaxSpread`, default `0` = off) - Points. Entries are refused when the spread
  exceeds this. WIN ticks in 5 points (R$1.00/contract) and spreads widen around the open.
- **ATR stop scaling** (`AtrPeriodo`, `AtrMultiplicador`, default `0` = off) - When `AtrPeriodo`
  is set, stop distances scale with recent true range relative to a longer-run average, then are
  still clamped to your `StopLossMin`/`StopLossMax`. Your bounds remain the authority.
- **Volatility gate** (`FiltroVolatilidade`, default `0` = off) - Refuse entries when current ATR
  exceeds N× its own average. A fixed point stop sized for a quiet session sits inside the noise
  of a violent one; standing down then is cheaper than being stopped out.
- **Progressive risk target** (`ProgressivoAlvo`, default `100` points) - The take-profit distance
  used when `Risk management = Progressive`. This was previously a hardcoded 100.

### Identity

- **Magic Number** (default `20260101`) - Identifies this EA instance on the account. Orders are
  stamped with it, the EA only books deals that carry it, only cancels its own pending orders,
  and refuses to modify positions it does not own. **Give every chart/instance a different
  value.** Leaving it at `0` restores the old permissive behaviour (not recommended).

### T1 Chart (main chart)

- **T1 Use Trendline** - Creates a trendline and only starts the operation when it prices breaks it;
- **T1 Trendline Extra** - Extra trend line value;
- **T1 Support and Resistance** - Only starts the operation when the T1 graphic displays tips and dips;
- **T1 thread Periods** - Amount of periods to be used in the thread;
- **T1 thread set Trend** - The thread in the T1 chart sets the trend. It only opens the operation if the thread is in favour of the operation;
- **T1 Moving Averange** - Number of periods used in the Moving Average;

### T2 Chart (Secondary Chart)

- **T2 Graph Extra** - Uses the secondary graph T2;
- **T2 Graph Time** - Time period used in graph T2;
- **T2 Support and Resistance** - Only starts the operation when the T2 graph displays tips and dips;
- **T2 thread Periods** - Amount of periods to be used in the thread;
- **T2 thread set Trend** - The thread in graph T2 defines the trend. It only opens the operation if the thread is in favour of the operation;
- **T2 Moving Averange** - Number of periods used in the Moving Average;

### Chart T3 (Tertiary Chart)

- **T3 Graph Extra** - uses secondary graph T3;
- **T3 Graph Time** - Time period used in graph T3;
- **T3 Support and Resistance** - Only starts the operation when the T3 chart displays tips and dips;
- **T3 thread Periods** - Amount of periods to be used in the thread;
- **T3 thread set Trend** - The thread in graph T3 defines the trend. It only opens the operation if the thread is in favour of the operation;
- **T3 Moving Averange** - Number of periods used in the Moving Average;

### Stop Loss Options

- **Stop Loss Min** - Minimum point difference between entry price and Stop Loss;
- **Stop Loss Max** - Maximum point difference between entry price and Stop Loss. If **Force entry** is active, the Stop Loss will be reduced to the value of **Stop Loss Max**, otherwise the operation will not be performed.
- **Extra Stop** - Additional Stop Loss points;
- **Stop Initial** - This is the Stop Loss model used to open the operation. Stop Loss types are valid for T1, T2 or T3 charts and are:
    * **Stop Fixed** - The Stop Loss value is a fixed value, based on the field **Stop Fixed value**;
    * **thread** - The Stop Loss is initially in the thread position and the price follows the change;
    * **Top/Bottom** - Stop Loss rises/falls as a new top or bottom appears;
    * **Worst Candle** - Stop Loss rises/falls below/above the previous Candle;
    * **Current Candle** - Stop Loss rises/falls below/above the current Candle;
- **Stop Fixed value** - Fixed Stop Loss value. The <Strong>Stop Initial</Strong> must be marked as **Stop Fixed**;
- **Force entry** - If active, the operation will be initialized by adjusting the Stop Loss value to **Stop Loss Max**. If it is not active, it will only initialize the operation if the Stop Loss value is within the limit of **Stop Loss Max**;

### Increase of position

- **Run Position Increase** - Use position increase. When you reach a new goal, if the volume is greater than zero the position will be increased;
- **Run Position Stop Extra** - Extra Stop Loss value used only for position increase;
- **Run Position Increase Minimal** - Minimum value that the price must move to allow a new entry;

### Break Even Options

- **Break Even Position** - Position where Break Even moves Stop Loss to the entry price position of the operation + **Break Even Value**;
- **Break Even Value** - Entry price + this field to move the Stop Loss;
- **Break Even Volume** - Volume to be performed when Break Even is reached. When negative will  the position, when positive will increase the position;

### Volume Options

- **Initial volume** - Initial operating volume;
- **Maximum volume** - Maximum volume of the operation. If increasing the running position is enabled, the volume may not pass this value;

#### Objective 1

- **Objective 1 Condition** - Condition for achieving objective 1. See options in **Entry condition**;
- **Objective 1 Volume** - Volume to be made when Objective 1 is reached. When negative will take the position, when positive will increase the position;
- **Objective 1 Position** - Fixed value for achieving objective 1.  **Objective 1 Condition** shall be marked as **Fixed Position**;
- **Objective 1 Stop** - This is the Stop Loss type used from the moment you reach target 1. See more details in the fields **Initial stop**;

#### Goal 2

- **Objective 2 Condition** - Condition for achieving objective 2. See options in **Entry condition**;
- **Objective 2 Volume** - Volume to be achieved when target 2 is reached. When negative will take the position, when positive will increase the position;
- **Objective 2 Position** - Fixed value for achieving objective 2.  **Objective 2 Condition** shall be marked as **Fixed Position**;
- **Objective 2 Stop** - This is the Stop Loss model used from the moment you reach target 2. See more details in the fields **Initial stop**;

#### Goal 3

- **Objective 3 Condition** - Condition for achieving objective 3. See options in **Entry condition**;
- **Objective 3 Volume** - Volume to be achieved when target 3 is reached. When negative will take the position, when positive will increase the position;
- **Objective 3 Position** - Fixed value to achieve objective 3. <Strong>Objective 3 Condition</Strong> must be marked as **Fixed**;
- **Objective 3 Stop** - This is the Stop Loss model used from the moment you reach target 3. See more details in the fields **Initial stop**;

## Before You Run It

LadinoBot is a rule-based, fully-automated Expert Advisor. It is **not** a money-printing
machine: no parameter set in this repository is validated, and none is a recommendation. Read
this before attaching it to a funded account.

- **Test on demo first.** Run the strategy tester, then a demo account, before any real money.
  No parameter set in this repository is a recommendation.
- **Give every instance its own `MagicNumber`.** As of this release the EA stamps its magic on
  every order, ignores deals that are not its own, and only cancels or modifies its own work.
  Set a distinct value per chart. This is what makes running more than one instance safe; leaving
  the input at `0` re-enables the old account-wide behaviour, which is not recommended.
- **`BreakEven = 0` disables break-even.** The block only arms when the input is greater than
  zero. `BreakEven` is the trigger distance; `BreakEvenValor` is the offset placed above/below
  entry; `BreakEvenVolume` must also be positive for stop orders to be scheduled.
  ⚠️ **Before this release break-even silently never worked at all** — the setting wrote one
  variable and the arming logic read another. If you tuned around it, re-test.
- **`InicialVolume` / `MaximoVolume` are in contracts, not lots.** For B3 mini contracts
  (WIN/WDO) 1 contract is the usual retail unit.
- **`ValorPonto`, `ValorCorretagem` and `GanhoMaximo`/`PerdaMaxima` are broker- and
  contract-specific.** The defaults target the Brazilian mini-index (WIN: R$0.20 per point,
  20% of the full contract). They will misreport profit/loss if you point them at another market.
- **`ValorPonto` and `Asset type` are now actually applied.** Before this release they were
  silently ignored: the EA always computed P&L at R$0.20 on an index contract, whatever you
  chose. If you had tuned parameters around that, your results were measured against the
  defaults, and A/B results from earlier versions are not comparable.
- **The daily loss cap is real, but it is not a guarantee.** It is enforced at entry, using the
  configured `ValorPonto` and the EA's own view of open P&L. It cannot stop a gap, a broker
  rejection, or a loss larger than the stop. It reduces the most common failure mode — a bad day
  running past its limit — it does not remove it.
- **Position size is still fixed.** The bot does not size from account equity; `InicialVolume`
  is contracts, and `Daily Max Loss` caps the *trade's* risk against the stop distance but not
  your account's real leverage.

### Trade journal

Every realisation is appended to `MQL5/Files/LadinoBot_<symbol>_<magic>.csv` — `;`-separated,
one row per close (a position scaled out across objectives produces one row per objective):

```
data;simbolo;magic;direcao;contratos;entrada;saida;pontos;bruto;custos;liquido;resultado
2026.12.02 11:04:31;WINZ26;20260101;SELL;2;125430;125380;50;20.00;-0.32;19.68;GANHO
```

It is written for the monthly DARF reconciliation, not for marketing. `custos` is negative
(brokerage is a cost); `liquido` is `bruto + custos` and is the figure to carry into your
monthly apuração. **This is a convenience record, not tax advice** — verify against your
broker's notas de corretagem before filing.

### Before you trade someone else's money

- **The base rate is against you.** A CVM-record study of 19,646 Brazilians who began day trading
  mini-Ibovespa futures found that of the 1,551 who persisted past 300 sessions, **97% lost money
  after fees** and 1.1% out-earned the minimum wage. A 2025 survey of ~34,000 B3 day traders found
  **72% lost money** over twelve months. No parameter set in this repository is evidence against
  those numbers.
- **Prop firms:** many restrict or prohibit Expert Advisors, and rules differ by firm. The figure
  "80% of firms ban EAs" circulates widely but is single-source and unverified. **Check your
  firm's terms before attaching this EA to a funded account.**
- **Brazilian tax:** day-trade gains are taxed at **20%**, payable monthly by DARF (code 6015)
  by the last business day of the following month. Late payment accrues roughly 0.33 per day.
  There is no annual exemption for day trading or futures. The EA now writes a CSV journal (below)
  to make that filing tractable, but it is a convenience record, not tax advice.

The full reasoning, with sources, is in [`docs/MARKET-2026.md`](docs/MARKET-2026.md); the code
audit and prioritised backlog are in [`docs/AUDIT.md`](docs/AUDIT.md); the standards this project
holds itself to — including what it refuses to do — are in [`docs/PRINCIPLES.md`](docs/PRINCIPLES.md).

## Verify this yourself

The repository ships the checks it uses. They need no dependencies and no MetaTrader install:

```bash
python3 tools/verify.py        # 7 static checks; exits non-zero on any finding
```

They run in CI on every push and pull request. What they check, and why each one exists:

| Check | The defect it was written for |
|---|---|
| method resolution | a declared method with no body, or a body with no declaration |
| member shadowing | a subclass redeclaring a base member — the A2/A2b defect, twice |
| input wiring | an `input` that never reaches a setter — the A3 defect |
| division safety | division by an unguarded variable — S1/S2/S3 |
| message constants | a log string defined and never used |
| order magic | an `OrderSend` without an identity stamp — the A1 defect |
| file framing | a file mixing CRLF and LF |

**What these checks do not prove:** they cannot tell you the code compiles, and they cannot tell
you the strategy is profitable. Nobody can tell you the second one. The first requires MetaEditor,
which is a Windows GUI tool and does not run in CI here. **A compile is the merge gate for every
change to this repository.**

## Strategy, in one paragraph

LadinoBot combines the **HiLo Activator** (a `gann_hi_lo_activator_ssl`-style indicator supplied
in `Indicators/`) with a moving average, on up to three chart timescales (T1 main, T2/T3
secondary and tertiary). A trade is proposed when HiLo flips trend and price crosses the moving
average, optionally filtered by trendlines, support/resistance and candlestick patterns. A
resulting stop is computed from the chosen `Stop Initial` model, and the position is managed
through break-even and up to three fixed objectives that can scale out or add volume.

## Histórico de lançamentos

* 1.03 (unreleased)
    * Fixed: closing a position returned the operation state to `SITUACAO_ABERTA`
      ("open") instead of `SITUACAO_FECHADA`, so break-even and the objective ladder
      could act on a trade that had already been closed. See `docs/AUDIT.md`.
    * Fixed: `Experts/LadinoBotTest.mq5` declared its parameters without `input`, so it
      could not be configured or optimised in the Strategy Tester.
    * Added: `docs/AUDIT.md` (audit + roadmap) and `tools/patch_audit_fixes.py`.
* 1.02
    * Initial configuration revised and working
* 1.01
    * Initial version with organized code and unused objects removed
* 1.00
    * Initial version

## Meta

Rodrigo Landim - [@Landim32Oficial](https://twitter.com/landim32oficial) - rodrigo@emagine.com.br

Distributed under the GPLv2 license. See `LICENSE` for more information.

[https://github.com/landim32/LadinoBot](https://github.com/landim32/LadinoBot)

## Other Contributors

Juan Quinche (English README version) [https://github.com/juan12425](https://github.com/juan12425)

## How to Contribute

1. _fork_ the project (<https://github.com/landim32/LadinoBot/fork>)
2. Create a _branch_ for your modification (`git checkout -b landim32/LadinoBot`)
3. Do _commit_ (`git commit -am 'Add some fooBar'`)
4. Push_(`git push origin landim32/LadinoBot`)
5. Create a new _Pull Request_


## Donations

1. BTC: [18muAc1ktnJRbucfru4fkcgCwUNcTEbnJG](bitcoin://18muAc1ktnJRbucfru4fkcgCwUNcTEbnJG)



 

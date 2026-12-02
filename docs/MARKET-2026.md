# LadinoBot-AI — Competition, Market and Industry Research (2026)

**Date:** 2 December 2026
**Companion to:** [`AUDIT.md`](AUDIT.md) — that document covers the code; this one covers the market the code competes in.
**Method:** desk research on published market data, broker and regulator statistics, and academic evidence, retrieved 2 December 2026. Sources are listed at the end; every number below is attributed.

> This document makes no profitability claim for LadinoBot and none should be read
> into it. Several of the findings below are reasons to be *more* cautious about
> automated day trading, not less.

---

## 0. Why this research exists

The first audit established that LadinoBot is structurally sound but carries
correctness defects. Fixing code, however, does not tell you *what to fix first*
or *who the EA is for*. Those are commercial questions, and they have unusually
good public data behind them in 2026 — better than at any point in the EA
market's history, because both the prop-firm industry and the Brazilian exchange
now publish outcome statistics.

Three findings drove the prioritisation in this round:

1. **Daily drawdown is the specific failure mode, not total drawdown.** The
   prop-firm data and the B3 data agree, from opposite directions.
2. **B3's retail day-trade base is large, shrinking, and measurably loss-making**
   — which changes what an honest product should be.
3. **The EA market's price floor has collapsed to $30** while its ceiling has
   risen past $2,000. Competing on price is not available; competing on
   verifiability is.

---

## 1. The EA market in 2026: a barbell, not a market

MQL5 Market pricing in 2026 is bimodal. At the bottom, the platform's minimum
purchase price is **$30**, and vendors use it aggressively: FXEA365 ran a Black
Friday promotion selling *every* EA at $30 buy / $20 per month rent, explicitly
noting "$30 is the lowest price the Market allows for a purchase" [1]. Their
normal model is a rising ladder — $35, $49, $79, $99, and upward — plus rental
from $30/month [1][2].

At the top, prices have detached from any engineering rationale. An LSTM/gold EA
launched November 2025 at **$2,299**, rising $200 every five sales to a **$5,000**
ceiling, with a 4.92/5 rating from 50+ reviews [3]. Gold-oriented systems cluster
at $740–$900 [4]. Mid-market frameworks sit at $169 with rental at $50/3 months
and $90/year [5].

Two things follow.

**The $30 floor is not a discount, it is a signal.** When a vendor can sell at the
platform minimum, the marginal cost of the software is near zero and the price is
carrying no information about quality. Buyers in that segment have learned to
assume the worst, which is why the *demo download* funnel matters more than the
price: one premium listing reports **2,125 demo downloads against 12 activations**
[3]. Attention is cheap; trust is not.

**The barbell leaves a gap at "free, auditable, documented".** There is no
commercial incentive to occupy it — you cannot sell it — but it is exactly where
an open-source repository can stand. LadinoBot is already MIT/GPL-licensed and
public; the gap is not the licence, it is the *evidence*.

### 1.1 The credibility problem is measurable

The 2026 commentary on MT5 EAs converges on one complaint: systems are built to
pass a backtest rather than to trade [6]. The same critique notes that
"AI"-branded EAs number in the hundreds while independent verification remains
rare, and cites a $799 martingale system that came close to destroying a funded
account [7].

For a WIN/WDO EA the comparison set is a closed-source shelf at roughly **$100
buy / $30 per month rent** — Armageddon Trader, Betovem, Zé Trader, Infinite B3,
Cangaceiro, Supimpa, Mago and others [8]. Almost none publish a reproducible
backtest specification. An EA that publishes *its inputs, its data source, its
cost assumptions and its drawdown* is not competing on features in that shelf; it
is competing on a different axis.

---

## 2. Prop firms: the daily-drawdown finding

The prop-firm industry is the closest thing to a controlled experiment on retail
risk management, because the rules are explicit and the failures are recorded.

| Measure | Value | Source |
|---|---|---|
| Overall challenge pass rate | 5–15% | industry aggregate [9] |
| FPFX Technologies, ~300k accounts | 14% pass; **7% ever receive a payout** | [9] |
| Phase 1 failures caused by **daily-drawdown breach** | **71%** | The Funded Trader [9] |
| Same measure, another firm's disclosure | **78.7%** | OneFunded [9] |
| Failures caused by maximum (trailing) drawdown instead | 20–30% | [9] |
| Consistency-rule breaches | 10–15% | [9] |
| Topstep: traders losing an account in a single day | **63%** | [9] |
| Funded traders losing funding within three months | ~85% | [9] |
| Typical rule set | 8–10% target, 4–6% daily loss, 6–12% max DD | [9] |

**The single most important number in this document is 71%.** Traders do not fail
these evaluations by slowly bleeding to a maximum-drawdown limit. They fail
because *one bad day* crosses the daily line. That is a risk-*pacing* failure, not
a risk-*sizing* failure, and it is precisely what a daily circuit breaker
addresses.

There is a second, less comfortable reading. If 71% of failures are daily-limit
breaches and 63% of traders lose an account in a single day, then the daily loss
cap is the binding constraint on survival in this industry — and an EA that does
not enforce one is not a conservative EA, whatever its stop-loss settings say.

Caveats worth stating plainly:

- These figures are **vendor-published**, from firms with an interest in
  emphasising how hard their rules are. The 71% and 78.7% are consistent with
  each other but are not independent.
- The claim that **"EA usage is banned at 80% of prop firms"** circulates widely
  but traces to a single aggregator, gitnux [10], and should be treated as
  unverified. What *is* safe to say is that a significant minority of firms
  restrict or prohibit automated trading, and that a user must check their own
  firm's terms before running any EA on a funded account.
- Prop-firm rules are typically *stricter* than what a retail B3 trader faces.
  The finding transfers as a statement about human behaviour under a daily loss
  limit, not as a statement about win rates.

---

## 3. The B3 / WIN market: large, shrinking, and measurably loss-making

### 3.1 Size and liquidity — the good news

WIN (mini-Ibovespa) and WDO (mini-dollar) remain among the most liquid index
futures in the world by contract count.

| Measure | Value | Source |
|---|---|---|
| Investors trading WIN monthly | **140,000+** | B3 [11] |
| Contracts traded, 2026-03-03 | **25.6M** — a four-year high | B3 [11] |
| All-time record | 27.1M contracts, 2022-01-24 | B3 [11] |
| B3 rank by contract count, Jan 2026 | world's largest futures exchange | FIA [11] |
| B3 equity ADTV, Sep 2026 | R$33.4bn | B3 [12] |
| B3 individual investors, Sep 2026 | 5.886M, +9.2% y/y | B3 [12] |
| WIN contract | 20% of full index contract, **R$0.20/point** | B3 spec [13] |
| Minimum margin per WIN lot | ~R$155 | broker schedules [13] |

For an EA developer this is an attractive venue: deep liquidity, a contract small
enough for retail accounts, a well-defined point value, and 140,000 monthly
participants to sell to. The `ValorPonto = 0.20` default in LadinoBot is correct
for WIN and should stay the documented default.

### 3.2 Outcomes — the bad news

The B3 retail day-trade base is not just loss-making in the generic "most traders
lose" sense. It has been measured directly, twice, with consistent results.

**Chague, De-Losso & Giovannetti** tracked **19,646 individuals** who began day
trading mini-Ibovespa futures between 2013 and 2015, using CVM records through
2017. Of the **1,551 who persisted for more than 300 trading days** — that is, the
survivors, the ones who did not quit — **97% lost money net of fees**. Average
daily net result: **−US$48.81**; median **−US$23.21**. Only **1.1%** earned more
than the Brazilian minimum wage. The authors tested explicitly for a learning
effect and found none: performance did not improve with experience [14][15].

**Grana Capital**, surveying ~34,000 B3 individual investors for *Valor Investe*
over August 2024 – July 2025, found **72% lost money** in the prior 12 months,
with an average loss of **R$7,827**. Of the total, 47% lost up to R$1,000, 20.5%
gained up to R$1,000, **344 investors lost more than R$100,000** and only **61**
gained that much [16].

**B3's own response** is telling: the exchange wants to *double* the number of day
traders, while noting that individual investors trading derivatives have been
**declining at an average 16% per year since 2021** [16]. The retail mini-futures
population is contracting, not growing.

### 3.3 What this means for a WIN/WDO EA

This is the part most EA marketing omits, and it should shape both the product and
the documentation.

1. **A WIN EA is sold into a population where 72% are currently losing.** Any
   honest product must assume its buyer is more likely to be in that 72% than in
   the 20.5% who gained up to R$1,000.
2. **The 140,000 figure is a churn pool, not a customer base.** With 16%/year
   decline in derivatives participation, a meaningful share of those 140,000 are
   new loss-makers replacing old ones.
3. **The strongest honest pitch is risk containment, not returns.** Given [14]
   and [16], claiming an edge is not credible. Claiming *"this EA will cap your
   daily loss at a number you choose, log every trade, and stop trading when the
   cap is hit"* is credible, useful, and matches the one intervention the prop
   data says actually matters (71% daily-DD breaches).

---

## 4. Tax and journaling: a B3-specific reason to ship the CSV journal

Brazilian day-trade taxation is a *monthly* obligation, not an annual one.

| Rule | Detail |
|---|---|
| Rate on day-trade net monthly profit | **20%** |
| Collection instrument | DARF, code **6015** |
| Due date | last business day of the **following** month |
| Late payment | ~**0.33%/day** interest, compounding |
| R$20,000/month exemption | swing-trade *stock* sales only — **does not apply** to day trading or to futures |
| Swing-trade rate (stocks/ETFs) | 15% |

Sources: [17][18].

This is the clearest product insight in the round-2 research. For a Brazilian
WIN/WDO day trader, a per-trade log is not a performance vanity metric — it is
**the raw material for a monthly tax filing**, and getting it wrong accrues
penalty at a third of a percent per day. Backlog item **B1 (trade journal to
CSV)** therefore has a compliance justification on top of the credibility one, and
should be described that way. It is also a feature almost none of the ~$100
closed-source shelf offers, because the shelf is sold internationally.

The journal's required fields are dictated by the tax use case, not by
convenience: date, direction, entry, exit, contracts, points, gross P&L, costs,
net P&L, and the magic number that ties a row to a specific EA instance.

---

## 5. Competitive position, restated

### 5.1 Where LadinoBot actually sits

| Axis | The field | LadinoBot |
|---|---|---|
| Price | $30 floor, $169 mid, $740–2,299 top [1][3][4][5] | Free, MIT/GPL |
| Source available | Almost never | Yes |
| Reproducible backtest spec | Rarely published | Roadmap (B4) |
| Trade journal / tax export | Rare | Roadmap (B1) |
| Enforced daily loss cap | Not advertised; 71% of prop failures are here [9] | **Shipped this round (A3)** |
| Multi-instance safety | Not advertised | **Shipped this round (A1)** |
| AI branding | Hundreds of listings [7] | Deliberately absent |

### 5.2 The three claims that are defensible

1. **"The risk limit you configure is the risk limit that runs."** This was false
   before A3: `PerdaMaxima` was never read by any decision, and position sizing
   used the *gain* target as synthetic capital. It is now true, and it is
   verifiable by reading two functions.
2. **"It cannot touch your other trades."** This was false before A1: the EA
   booked every deal on the symbol into its own P&L, and cancelled every pending
   order on the account. It is now true.
3. **"Every trade is logged in a form you can file."** Not yet built (B1), but the
   tax argument in §4 makes it the highest-value P1 item.

### 5.3 The claims that should **not** be made

- Any expected return, win rate, or profit factor. [14] and [16] make this
  indefensible.
- Any implication that automation converts the 72% loss rate into a gain.
  Automation removes *execution* errors, not *edge* absence.
- Any "AI" positioning. The market is saturated with it [7] and the term is
  actively damaging to credibility with informed buyers.

---

## 6. What this changes in the backlog

| Item | Change driven by this research |
|---|---|
| **A3** daily-loss breaker | Promoted to the top of P0. 71% of prop failures are daily-DD breaches [9]; the B3 loss data [14][16] says the same population is the buyer. **Shipped.** |
| **A1** magic number | Confirmed as a hard blocker, not a nicety. Without it the A3 breaker reads *other people's* P&L. **Shipped.** |
| **A2** shadow state | Confirmed: silently wrong P&L is worse than a visible failure, because the user cannot detect it. **Shipped.** |
| **B1** CSV journal | Upgraded from "credibility nice-to-have" to **tax-compliance feature**. Add magic number and cost columns for DARF reconciliation. |
| **B2** published track record | Unchanged in priority, but must report **max daily loss** alongside max drawdown, because that is the number the evidence says matters. |
| **B4** "verify this yourself" | Should include the B3 tax caveat and an explicit statement of the 72%/97% base rate. |
| **C3** risk as % of equity | Reinforced. Fixed-lot sizing is the mechanism by which one bad day becomes a 71% statistic. |
| *(new)* **B5** | **Document prop-firm compatibility**: state plainly that some firms restrict EAs, that the user must check their terms, and that the 80% figure is unverified. |

---

## 7. Limits of this research

- Several prop-firm statistics are **vendor-published** and mutually reinforcing
  rather than independent (§2).
- The "EA banned at 80% of firms" figure is **single-source and unverified**
  [10]. It is reported here as a claim, not a fact.
- The Chague et al. sample covers **2013–2017**. It is the best-quality evidence
  available on Brazilian day-trade outcomes, but it predates the current market
  structure; the Grana Capital survey [16] covers 2024–2025 and points the same
  way.
- B3 volume and investor counts are exchange-reported and reliable; the *outcome*
  data is not exchange-reported and comes from academic and industry studies.
- No claim here is about LadinoBot's own performance. **The EA has still never
  been compiled or run** (see AUDIT §6); these are market facts, not results.

---

## References

1. MQL5 Blogs — *Black Friday 2026: Every FXEA365 Expert Advisor Is $30* (27 Nov 2026) <https://www.mql5.com/en/blogs/post/782302>
2. MQL5 Blogs — *Launch Pricing: Every FXEA365 EA Is Now $99* (1 Aug 2026) <https://www.mql5.com/en/blogs/post/773502>
3. newyorkcityservers.com — *AI Forex Robot MQL5 Review* (10 Dec 2025) <https://newyorkcityservers.com/blog/ai-forex-robot-mql5-ea-review-2026>
4. MQL5 Market — *AiX Gold MT5* (listing, Nov 2026) <https://www.mql5.com/en/market/product/205213>
5. globegain.com — *ExpertSMC* (15 Sep 2026) <https://globegain.com/community/expertsmc>
6. fivetecglobalcapital.com — *Most MT5 Expert Advisors Are Built to Pass a Backtest, Not to Trade Live* <https://www.fivetecglobalcapital.com/blogs/mt5-expert-advisors-explained>
7. blodsalgo.com — *Best EA on MQL5 Market: 7 Rules From a Top Seller* <https://blodsalgo.com/blog/en/mql5-market-best-expert-advisors-guide/>
8. MQL5 Market — B3/WIN EA listings <https://www.mql5.com/en/market/product/134920> · <https://www.mql5.com/en/market/product/74220> · <https://www.mql5.com/en/market/product/76768>
9. Prop-firm failure statistics — industry aggregate drawing on The Funded Trader, OneFunded, FPFX Technologies and Topstep disclosures, retrieved 2 Dec 2026
10. gitnux — EA-usage restriction claim (single source, **unverified**) <https://gitnux.org/>
11. B3 — volume and investor statistics for WIN, incl. 25.6M contracts on 2026-03-03 and 140k+ monthly WIN traders; FIA ranking for Jan 2026
12. B3 — equity ADTV R$33.4bn and 5.886M individual investors, Sep 2026
13. B3 contract specification — WIN at 20% of index contract, R$0.20/point; broker margin schedules (~R$155/lot minimum)
14. Chague, De-Losso & Giovannetti — *Day Trading for a Living?* (SSRN 3423101) <https://ssrn.com/abstract=3423101>
15. tradicted.com — *97% of Persistent Brazil Day Traders Lost Money* (18 Jun 2026) <https://www.tradicted.com/research/chagu-day-2020/>
16. Valor International — *B3 adopts strategy to double number of day traders* (28 Aug 2025), reporting Grana Capital survey of ~34,000 investors <https://valorinternational.globo.com/markets/news/2025/08/28/b3-adopts-strategy-to-double-number-of-day-traders.ghtml>
17. journalplus.co — *B3 Trading Journal* (updated 23 Aug 2026) — 20% IR, DARF 6015, monthly deadline <https://journalplus.co/markets/b3-trading-journal/>
18. Receita Federal rules as summarised in [17] and in broker day-trade tax guides

# LadinoBot-AI — Code Audit, Market Position & Roadmap

**Date:** 2 December 2026
**Baseline:** `master` @ `2aa8043` (merge of PR #19, English README)
**Scope:** static audit of the MQL5 source, market/industry comparison, prioritised backlog.

> This document describes what the code *does* and what is *missing*. It makes no
> profitability claim, and none should be read into it. Nothing here is a
> recommendation to trade.

---

## 1. Executive summary

LadinoBot is a **single-symbol, single-strategy MetaTrader 5 Expert Advisor** built around the
HiLo Activator, a moving average, and up to three chart timescales, with break-even and a
three-step objective ladder. The architecture is sound and unusually well-organised for a
public MQL5 repository: a clean class chain from `LTrade` → `LadinoBase` → `LadinoCore` →
`TradeIn` → `TradeOut` → `LadinoView` → `LadinoBot`, with the trade lifecycle behind virtual
callbacks (`aoAbrirPosicao`, `aoFecharPosicao`, `aoAtingirGanhoMax`, `aoAtingirPerdaMax`).

The audit found **two defects** that materially affect behaviour, plus a cluster of design
limits that explain most of the gap against the 2026 competitive field. Both defects are fixed
on the audit branch; the limits are the backlog in §5.

---

## 2. Confirmed defects (fixed)

### F1 — Closing a position left the state machine believing it was still open

**File:** `Include/LadinoBot/LadinoBot.mqh` — `LadinoBot::aoFecharPosicao()`
**Severity:** high — affects break-even and the objective ladder on every closed trade.

```mql5
// before
void LadinoBot::aoFecharPosicao(double saldo) {
   _negociacaoAtual = INDEFINIDA;
   atualizarNegociacaoAtual();
   _operacaoAtual = SITUACAO_ABERTA;   // <-- "a position is open"
}
```

`SITUACAO_ABERTA` is not a neutral state. It is the arm condition for two downstream blocks:

- `TradeOut::executarBreakEven()` moves the stop only when
  `_operacaoAtual == SITUACAO_ABERTA` (TradeOut.mqh:330 and :358).
- `LadinoBase::alterarOperacaoAtual()` treats `SITUACAO_ABERTA` as rung zero of the
  objective ladder (LadinoBase.mqh:187).

After a stop-out the enum therefore still read "open". A subsequent entry inherited that
stale rung, so break-even could arm before the new trade had reached its own trigger, and the
ladder restarted from the wrong step.

**Fix:** reset to `SITUACAO_FECHADA` and clear `_ultimoStopMax` so a new trade arms its own
monitoring. Verified by diff; see `tools/patch_audit_fixes.py`.

### F3 — The tester EA could not be configured

**File:** `Experts/LadinoBotTest.mq5`
**Severity:** high for anyone trying to validate a setup.

All 58 parameters were declared **without the `input` keyword**:

```mql5
ENUM_HORARIO      HorarioEntrada = HORARIO_1000;   // Start Time
```

Plain globals still compile and still hold their defaults, so the EA *ran* — it just could not
be reconfigured, optimised, or graded in the Strategy Tester. Since the Strategy Tester is the
only honest way to evaluate a parameter set, this made the shipped test tool useless.

**Fix:** restored `input` on all 58 parameters, preserving order, defaults and labels so the
tester file matches `Experts/LadinoBot.mq5` one-for-one.

### Reviewed and *not* defects

- `setForcarEntrada(...)` is already called in both EAs (LadinoBot.mq5:123). An earlier pass
  flagged it as unwired; that was a false positive, recorded here so it is not "fixed" twice.
- All 58 setter calls resolve to a distinct declared method. No undeclared implementations were
  found by the static check, so nothing in the fixed set is a speculative change.

---

## 3. Design limits (not bugs — backlog, see §5)

These are not defects; they are structural choices that the 2026 market now penalises.

| # | Limit | Where | Impact |
|---|-------|-------|--------|
| L1 | **No magic number.** Orders are sent with `_req.magic` unset, and positions are found with `PositionSelect(_Symbol)`. | `LTrade.mqh:221,267,326,435,596,680,775` | Two instances on one symbol cannot distinguish their positions. A portfolio of several strategies is unsafe. |
| L2 | **Parallel state in `LadinoBase`.** `_TipoAtivo`, `_ValorPonto` and `_BreakEven` are redeclared there while `LTrade` keeps its own *private* `_tipoAtivo`, `_valorPonto`, `_breakEven`. | `LadinoBase.mqh:27,30` vs `LTrade.mqh:32,34,15` | The Expert calls `setValorPonto`/`setTipoAtivo` on `LadinoBase`, but all brokerage and P&L maths reads `LTrade`'s private copies, which stay at the constructor defaults (0.2 / `ATIVO_INDICE`). Every computed result is right only while the defaults happen to match the user's inputs — and they silently disagree. |
| L3 | **Risk management is a rename input.** `ENUM_RISCO` has `RISCO_NORMAL` and `RISCO_PROGRESSIVO`; both are read in `TradeIn`, but there is no per-trade risk budget and no equity-based sizing. | `Utils.mqh:153`, `TradeIn.mqh:351-376` | Position size comes from `InicialVolume` alone. Nothing caps loss at a % of account. |
| L4 | **Daily cap is not an equity circuit breaker.** `PerdaMaxima`/`GanhoMaximo` are checked against a running cash figure (`_financeiroAtual`, reset on each `abrirPosicao`), not against the day's realised **plus open** P&L, and there is no hard halt for the remainder of the session. | `LTrade.mqh` (`_financeiroAtual`), `LadinoBase` (`_diaAtual`) | A losing open position is invisible to the cap until it closes; a bad session can continue past the intended limit. |
| L5 | **Fixed stop distances in points only.** No ATR/volatility scaling and no spread/slippage guard. | `TradeIn` / `LTrade` | The same point offset is a different risk in different volatility regimes. |
| L6 | **No trade-level journal.** Logs go to `LogPanel` (chart) only. Nothing is written to a file for post-hoc analysis. | `Views/LogPanel.mqh` | Cannot audit live behaviour, which is precisely the evidence buyers now ask for. |
| L7 | **No verification harness.** No CI, no unit tests, no compiled-check step. | repo root | Regressions can only be caught by hand in MetaEditor. |

---

## 4. Market and industry position (2 December 2026)

### 4.1 The market is large and saturated at the bottom

- MetaTrader 5 is the dominant retail automation platform; MetaQuotes' ecosystem holds the
  largest EA marketplace by volume, and MT5 trading volume has passed MT4 [10].
- The MQL5 Market carries **roughly 10,000 Expert Advisors**, priced from about **$30 to
  $3,000**, with the MQL5 Marketplace listing **over 10,000 EAs** as of mid-2026 [3][8].
- The MQL5 Market itself reports in its live feed a catalogue in the **~68,000-product** range
  across all product types (EAs, indicators, utilities) [5][9].
- The EA/algorithmic trading segment is projected to reach about **$4.33bn by 2034 at ~6% CAGR**,
  with retail traders now an estimated **38.5%** of algorithmic trading activity [1].

### 4.2 The industry's actual problem is credibility, not supply

This is the finding that matters for LadinoBot's positioning:

- The dominant failure mode is documented plainly: **most EAs are built to pass a backtest, not
  to trade live**, and the majority ship "polished sales pages, impressive backtests, and no
  verified live trading history whatsoever" [3].
- Best-practice screening now demands **live signals with at least six months of history** and a
  **growth-to-drawdown ratio of at least 3:1** — not peak historical return [8].
- Independently verified live track records are rare enough to be called out as an exception [3].

So the differentiator in 2026 is **verifiability**: a documented, auditable, demo-validated
track record and honest risk disclosure. A free, open-source EA that is *honest about its
limits* is more defensible in this market than another $99 "profitable" robot.

### 4.3 Where the 2026 field has moved

| Capability | 2026 field | LadinoBot today |
|---|---|---|
| Regime adaptation | Regime detection switching sub-strategies (trend / range / high-vol); called out as addressing "the most common failure mode of conventional EAs" [3] | None — identical logic in every regime |
| AI/LLM integration | 340+ EAs with "AI"/"GPT" in the name, up from <40 in early 2024; real LLM-architecture EAs command $2,000–$5,000 and $150–$300/month [4] | None (and this is not automatically a weakness — see §4.4) |
| Runtime-safe risk layer | Independent, broker-native risk controls that survive a dashboard/process failure [3][4] | Partial — caps exist, no equity-based budget |
| Multi-strategy portfolios | Magic-number namespacing, per-strategy circuit breakers | **Absent (L1)** — hard blocker |
| Verified evidence | Myfxbook / MQL5 signal with 6+ months, growth:DD ≥ 3:1 [8] | Absent (L6, L7) |
| Native platform AI | MT5 added native MCP/agentic AI surfaces in 2026 [6] | Out of scope for a community fork |

### 4.4 Honest read on "add AI"

The AI-EA segment is crowded and noisy: the same 2026 reporting documents an "$799 AI EA" that
added to a losing position three times and drove a funded account to within 0.2% of its
drawdown limit [4]. Adding "GPT" to the name would not improve LadinoBot and would damage the
one asset it actually has — a clean, readable, auditable codebase. **Recommendation: do not
pursue LLM integration.** Invest in verifiability and the risk layer instead, which is where
the evidence of buyer demand actually is.

### 4.5 LadinoBot's own niche (B3, Brazil)

The EA's defaults — `ATIVO_INDICE`, point values, `GanhoMaximo`/`PerdaMaxima`, Portuguese
naming, Portuguese documentation — place it squarely in the **Brazilian mini-index (WIN) /
mini-dollar (WDO)** retail day-trade market. That is a crowded but *specific* niche: a MQL5
search for B3 EAs returns a deep catalogue of WIN/WDO systems (Armageddon Trader, Betovem,
Zé Trader, Infinite B3, Cangaceiro, Supimpa, Mago, and others), many priced at **$100 buy /
$30 per month rent**, several with free demos [1][2][3][4][5].

Two consequences:

1. **Price is not the differentiator** — the niche clusters at ~$100. An open-source,
   MIT/GPL-licensed, honestly-documented WIN/WDO EA is a genuinely distinct offer in a
   closed-source shelf.
2. **The niche is well understood by its buyers**, who already know what day-trade, horários,
   meta diária and fixed stops mean. Documentation should speak that language, not generic
   forex boilerplate.

---

## 5. Prioritised backlog

Ordered by (risk avoided × evidence of market demand) ÷ effort. P0 items are safety; P1 items
are the differentiators the market actually rewards.

### P0 — correctness and safety (do before promoting the EA)

| ID | Item | Fixes | Notes |
|----|------|-------|-------|
| **A1** | **Magic number + position ownership filter.** Add an `input long MagicNumber`; set `_req.magic` on every `OrderSend`; replace each `PositionSelect(_Symbol)` gate with a select-by-magic helper; keep the existing `POSITION_MAGIC` reads on modify/close. | L1 | Hard blocker for portfolios. Highest-value single change in this list. |
| **A2** | **Remove the parallel state in `LadinoBase`.** Make `LTrade`'s `_tipoAtivo`, `_valorPonto`, `_breakEven*` `protected`, delete the `LadinoBase` duplicates and its shadowing accessors, and let the inherited ones serve. | L2 | Fixes silent disagreement between configured and computed P&L. Must be done carefully: `getBreakEven*` are currently split across two classes. |
| **A3** | **Daily-loss circuit breaker on equity.** Halt new entries when `day realised + open P&L ≤ -PerdaMaxima`, with an explicit re-arm at the next session and a logged reason. | L4 | The weakest safety property in the system: the current cap samples cash only, so an open loss can run past it. |
| **A4** | **Spread / max-slippage guard before entry.** Reject an entry when spread exceeds a configurable ceiling. | L5 | Cheap; prevents the worst fills. |

### P1 — verifiability and trust (the actual differentiator)

| ID | Item | Fixes | Notes |
|----|------|-------|-------|
| **B1** | **Trade journal to CSV** (`MQL5/Files/LadinoBot_<symbol>_<magic>.csv`): timestamp, direction, entry/exit, points, P&L, stop model, reason. | L6 | The raw material for any honest evidence claim. |
| **B2** | **Publish a demo track record** with the journal as its source of truth. Report growth **and** max drawdown, and state the ratio. | L6, §4.2 | Directly answers the field's #1 trust objection [3][8]. |
| **B3** | **`docs/` verification harness + CI**: a MetaEditor headless compile check (`.mq5` → `.ex5`) on push, plus the static checks used for this audit (`tools/`) as a lint pass. | L7 | Prevents exactly the two defects found here from recurring. |
| **B4** | **One-page "Verify this yourself"** in the README: how to reproduce a backtest (data source, period, spread/commission, deposit), and what a result does *not* prove. | §4.2 | Cheap credibility with an informed audience. |

### P2 — strategy quality

| ID | Item | Notes |
|----|------|-------|
| **C1** | **Adaptive stops** — ATR-scaled `StopLossMin`/`StopLossMax` and objective distances instead of fixed points. | L5. Removes the most common "it worked in 2023" failure mode. |
| **C2** | **Regime gate** — a volatility/trend-regime filter that can stand the strategy down (not switch strategies). | [3] identifies regime-blindness as the field's core weakness; a *gate* is far safer than auto-switching and is testable. |
| **C3** | **`ENUM_RISCO` made real** — per-trade risk as a % of equity, position size derived from stop distance and tick value. | L3. This is what `RISCO_PROGRESSIVO` promises but does not deliver. |
| **C4** | **Sample-out / walk-forward protocol** documented and scripted. | Prevents selecting parameters on peak historical return [8]. |

### Explicitly **not** planned

- LLM/"AI" branding, model inference, or external API calls from the EA (§4.4).
- Selling signals or promising returns. The repository's value is that it does neither.

---

## 6. Method

- Static reading of all 18 MQL5 sources (most UTF-16LE), converted to UTF-8 in a scratch area
  so standard tooling could scan them.
- Mechanical checks, each scripted and re-runnable:
  - every `Class::method` implementation resolved against its header declaration;
  - every private/protected member of each base compared with each subclass for same-name and
    case-differing shadow declarations;
  - every `input` compared between the two Expert files;
  - byte framing (BOM + CRLF) compared against `HEAD` after every edit.
- Market evidence from the sources cited in §4, retrieved 2 December 2026.

**What this audit cannot claim:** MQL5 was not compiled or executed here (MetaEditor is a
Windows GUI tool and is not available in this environment). The two fixes are verified by
reading and by structural checks, **not** by a compile. The first action after merging should be
a MetaEditor compile of `Experts/LadinoBot.mq5` and `Experts/LadinoBotTest.mq5`, plus a Strategy
Tester run to confirm F1's close path behaves.

---

## References

1. AZ Big Media — *MetaTrader 5 expert advisors in 2026*
   <https://azbigmedia.com/business/metatrader-5-expert-advisors-in-2026-how-next-generation-platform-automation-is-reshaping-systematic-forex-trading/>
2. fortraders.com — *MetaTrader 5 Brokers in 2026*
   <https://fortraders.com/blog/metatrader-5-brokers>
3. fivetecglobalcapital.com — *Most MT5 Expert Advisors Are Built to Pass a Backtest, Not to Trade Live*
   <https://www.fivetecglobalcapital.com/blogs/mt5-expert-advisors-explained>
4. MQL5 Blogs — *MQL5 + LLM in 2026: The Real Architecture That Works*
   <https://www.mql5.com/en/blogs/post/769403>
5. MQL5.com — Market wall (live catalogue feed) <https://www.mql5.com/en/wall/market>
6. tradingvps.io — *MT5 vs cTrader in 2026* <https://tradingvps.io/mt5-vs-ctrader-in-2026-complete-comparison/>
7. myfxbook.com — *Trading with MetaTrader 5 in 2026* <https://www.myfxbook.com/articles/trading-with-metatrader-5-in-2026-for-beginners-and-beyond/6>
8. blodsalgo.com — *Best EA on MQL5 Market: 7 Rules From a Top Seller* <https://blodsalgo.com/blog/en/mql5-market-best-expert-advisors-guide/>
9. MQL5.com — Market wall, page 3 <https://www.mql5.com/en/wall/market/page3>
10. tradingtoolshub.com — *MetaTrader 5 Review 2026* <https://tradingtoolshub.com/review/metatrader-5/>
11. MQL5 Market — B3/WIN EA listings (Armageddon Trader, Betovem, Zé Trader, Infinite B3)
    <https://www.mql5.com/en/market/product/134920> · <https://www.mql5.com/en/market/product/74220> ·
    <https://www.mql5.com/en/market/product/76768> · <https://www.mql5.com/en/market/product/76366>

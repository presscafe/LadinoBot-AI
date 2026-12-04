# LadinoBot-AI — Code Audit, Market Position & Roadmap

**Date:** 2 December 2026
**Baseline:** `master` @ `fab0a31` (merge of PR #1), plus the round-2 fixes described in §2.
**Scope:** static audit of the MQL5 source, market/industry comparison, prioritised backlog.
**Companion:** [`MARKET-2026.md`](MARKET-2026.md) — the full round-2 competition and industry
research. This document keeps only the conclusions that changed the code.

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

The audit has found **five defects** that materially affect behaviour across two rounds. Round 1
(F1, F3) fixed a state-machine bug and a tester configuration bug. Round 2 found a worse class:
defects that made *configured parameters do nothing at all* (A1, A2, A3). Those are fixed now;
the remaining design limits are the backlog in §5.

The round-2 findings change the severity judgement of the whole audit. F1 and F3 were visible
failures — a stale state enum, an unconfigurable tester. A2 and A3 were **silent**: the user
set a point value, an asset type and a daily loss limit, and the EA ignored all three while
reporting plausible numbers. Silent wrongness is the more dangerous class, and it is why §6's
"never compiled" caveat matters more now than it did after round 1.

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

## 2b. Round-2 defects (fixed)

These were found by re-auditing after the round-1 merge. All three are *silent*: the EA
behaved plausibly and logged nothing unusual, which is why round 1 missed them.

### A2 — `ValorPonto` and `TipoAtivo` were configured but never used

**Files:** `LadinoBase.mqh` (duplicate members), `LTrade.mqh` (private originals)
**Severity:** critical — every monetary result was computed from defaults.

`LTrade` declared `_valorPonto` and `_tipoAtivo` as **private**. `LadinoBase`, its subclass,
redeclared them as `_ValorPonto` and `_TipoAtivo` and supplied the public accessors. The Expert
calls `setValorPonto()` / `setTipoAtivo()`, so configuration landed on `LadinoBase`'s copies —
while every brokerage, realised-P&L and open-P&L calculation inside `LTrade` read `LTrade`'s
own copies, which were only ever written by the constructor: `0.2` and `ATIVO_INDICE`.

The consequence is exact: setting `ValorPonto = 1` or `TipoAtivo = ATIVO_ACAO` changed nothing.
P&L was always computed as if one point were worth R$0.20 on an index contract. The two copies
also differed only by capitalisation, which is how the bug survived review — it reads as a typo,
not as two separate variables.

**Fix:** deleted `LadinoBase`'s duplicate members, its shadowing accessors, and
`void getTipoAtivo(ENUM_ATIVO value)` (a setter declared as a getter), then moved `LTrade`'s two
members from `private` to `protected` so the inherited setters are the single source of truth.
Verified: the setter and all twelve P&L reads now reference the same member.

### A3 — "Daily Max Loss" was inert, and "Daily Max Gain" bought position size

**File:** `LTrade.mqh` — `maxLote()`, `validarFinanceiro()`
**Severity:** critical — the EA's headline risk control did nothing.

`_perdaMaxima` was assigned by `setPerdaMaxima()` and **never read by any decision**;
`getPerdaMaxima()` had no callers anywhere in the repository. The documented `Daily Max Loss`
input was decorative.

Worse, `maxLote()` sized positions from:

```mql5
double saldo  = (_financeiro - _corretagem) + MathAbs(_ganhoMaximo);
double maxlot = MathFloor( saldo / (sl * 0.2) );
```

`_ganhoMaximo` — the *profit* target — therefore acted as synthetic capital. Raising your
profit ambition bought you a larger position, while your actual risk ceiling was ignored. (The
`0.2` was also a hardcoded point value, which masked A2: even after fixing the shadow, this
function would still have used the default.)

**Fix, two parts:**

1. `maxLote()` now sizes from `|_perdaMaxima| / (sl * _valorPonto)`, so a single trade cannot
   risk more than the configured daily maximum. If no loss limit is set, the requested size
   passes through unchanged, preserving legacy behaviour.
2. `limitePerdaDiariaAtingido()` adds a real breaker. It values the day as
   `(_financeiro - _corretagem) + precoPosicaoEmAberto()` — realised cash **plus open positions** —
   and gates `validarFinanceiro()`, the funnel both entry paths use. It logs once and calls
   `aoAtingirPerdaMax()`. An open losing trade now counts *before* it is closed, which is the
   case that matters.

`_perdaMaxima >= 0` means "no limit", matching the EA convention of entering a loss cap as a
negative number. The constructor now initialises `_ganhoMaximo`, `_perdaMaxima` and the new
`_perdaDiariaAtingida` flag; the first two were previously read uninitialised.

**Why this ranks above everything else in §5:** see `MARKET-2026.md` §2. Industry data attributes
**71%** of prop-account Phase-1 failures to daily-drawdown breaches rather than maximum
drawdown, and B3's own retail data shows the same population is where this EA is sold.

### A1 — No magic number: foreign trades booked, foreign orders cancelled

**File:** `LTrade.mqh` — all nine send paths, `aoNegociar()`, `cancelarOrdemPendente()`,
`alterarOrdem()`
**Severity:** critical — corrupts accounting *and* interferes with other strategies.

The EA sent every order with no magic number and filtered nothing on the way back in. Three
distinct consequences:

- **Read-side corruption.** `aoNegociar()` booked *every* `DEAL_ADD` on the symbol, including
  manual trades and other EAs. That fed `_financeiro` and `_posicoes`, and therefore — after A3 —
  the loss breaker itself. A neighbour's losses could halt this EA; this EA's losses could go
  unnoticed while a neighbour profited.
- **Account-wide cancellation.** `cancelarOrdemPendente()` looped every ticket in `OrdersTotal()`
  with no symbol or magic filter, cancelling other strategies' working orders. Two copies of this
  EA on different charts could cancel each other's pending orders mid-session.
- **Stop misdirection.** `alterarOrdem()` reused `PositionGetInteger(POSITION_MAGIC)` of whatever
  position happened to be selected, and could move the stop of a position the EA did not own.

**Fix:** a `MagicNumber` input (default `20260101`) wired into a `_magic` member; the magic
stamped on all eight request-building send paths plus the `finalizarPosicao()` close;
`aoNegociar()` ignoring deals whose symbol or magic is not ours; `cancelarOrdemPendente()`
matching symbol and magic before cancelling; `alterarOrdem()` refusing a position that does not
carry our magic. Magic `0` keeps the old permissive read behaviour, so a user who leaves the
input at zero is not broken.

### A4 — No spread guard on entry

**File:** `LTrade.mqh` — `validarFinanceiro()`
**Severity:** medium — cost, not correctness.

`StopLossMin`/`StopLossMax` are fixed **point** distances that assume a normal
spread. On WIN the tick is 5 points (R$1.00 per contract), and the spread widens
materially around the open and on news prints. A 30–50 point stop taken with an
abnormally wide spread has a different cost, and a different breakeven, than the
one the parameters describe.

**Fix:** a `MaxSpread` input in points, checked in `validarFinanceiro()` — the
single funnel both `inicializarCompra()` and `inicializarVenda()` pass through.
Refusals log once per episode rather than once per tick, and the flag resets when
the spread returns to normal. `MaxSpread = 0` disables the check, so existing
configurations are unaffected.

---

## 2c. Reviewed and *not* defects
---

## 2d. Round-3 defects (fixed)

Round 3 added a static checker (`tools/verify.py`) and pointed it at the tree. It found two
defects immediately, one of which was **more severe than the audit had recorded**.

### A2b — Break-even was never scheduled at all

**File:** `LadinoCore.mqh`, `LTrade.mqh`
**Severity:** critical — the feature was dead.

The same defect class as A2, in a place the audit had explicitly deferred as a refactor:

```mql5
// LadinoCore.mqh -- what the EA configures
int _BreakEven;
void LadinoCore::setBreakEven(int value) { _BreakEven = value; }

// LTrade.mqh -- what the arming logic reads
double _breakEven;
if (_breakEvenVolume > 0 && _breakEven > 0 && vtotal > 0) { ... }
```

`setBreakEven()` wrote `LadinoCore::_BreakEven`. The break-even block in `LTrade::abrirPosicao()`
read `LTrade::_breakEven`, which was private and only ever written by its own setter — which
nothing called. It stayed at 0, so the guard `_breakEven > 0` never passed and **no break-even
order was ever scheduled.**

Round 2 recorded this as "the `_breakEven` half of A2, deliberately deferred because it has call
sites in `LadinoCore`", expecting a refactor. It was an active bug of the same severity as A2,
and the deferral was a misjudgement: the audit treated a *known split* as a *design limitation*
when the split was the defect.

**Fix:** the members moved to `LTrade`'s `protected` section, `LadinoCore`'s shadow removed, and
its accessors repointed at the inherited members. A follow-on orphan
(`_BreakEvenVolume = 0;` in `LadinoCore`'s initialiser referring to the deleted member) was
caught by the same pass and would otherwise have been a compile error.

### S1b — `SYMBOL_VOLUME_STEP` can be zero

**File:** `LadinoBase.mqh` — `ativar()`
**Severity:** medium.

`MathMod(_volumeAtual, volPasso)` with `volPasso` from `SYMBOL_VOLUME_STEP`, which returns 0
before the symbol is synchronised — the same failure mode as S1. The traded size would have been
corrupted. Guarded to 1.

### S1-S4 — division by zero and a hidden constant

| ID | Where | Effect |
|----|-------|--------|
| S1 | 16 money-path sites | `MathMod(preco, tickMinimo)` with `tickMinimo == 0` produces a garbage price |
| S2 | `maxLote()` | divides by `sl * _valorPonto`, both user inputs; zero meant an infinite lot size |
| S3 | `executarAumento()` | divides by an unvalidated stop distance **on a live position** |
| S4 | progressive risk | invented a hardcoded 100-point take profit, overriding the user's objectives |

All four now fail closed. S4 became the `ProgressivoAlvo` input, defaulting to 100 so existing
behaviour is unchanged.

---

## 2e. What round 3 added

| Item | Detail |
|------|--------|
| **B3 (partial)** | `tools/verify.py` — 7 static checks, dependency-free — plus `.github/workflows/verify.yml` running it on every push and PR. The compile half is still open. |
| **C1** | ATR-scaled stops (`AtrPeriodo`, `AtrMultiplicador`), computed from price history rather than an indicator handle so there is no handle to leak and no dependency on a custom indicator being installed. |
| **C2** | Volatility regime gate (`FiltroVolatilidade`) on both entry paths. Returns *true* when history is unavailable, so a fresh chart cannot make the EA silently inert. |
| **C3** | `RiscoPorTrade` — `allowed = min(configured, equity-risk, remaining daily budget)`. The third term is the point: without it, A3 caps a single trade at the whole daily limit, which is a blast radius rather than a budget. |

All three strategy items default to **off**, so no existing configuration changes behaviour.



## 3. Design limits (not bugs — backlog, see §5)

These are not defects; they are structural choices that the 2026 market now penalises.

| # | Limit | Where | Impact |
|---|-------|-------|--------|
| ~~L1~~ | ~~**No magic number.**~~ **Fixed in round 2 as A1.** Orders now carry a `MagicNumber`; deals and pending orders are filtered by symbol and magic. | `LTrade.mqh` (all send paths) | Was worse than recorded: `cancelarOrdemPendente()` cancelled every pending order on the *account*, and `aoNegociar()` booked every deal on the symbol. See §2b. |
| ~~L2~~ | ~~**Parallel state.**~~ **Fully closed in round 3 (A2 + A2b).** Both halves were active bugs, not latent risks. | `LadinoBase.mqh`, `LadinoCore.mqh` | The `_BreakEven` half turned out to be **worse than the audit assumed**: `setBreakEven()` wrote `LadinoCore::_BreakEven` while the arming code read `LTrade::_breakEven`, which stayed 0 — so break-even orders were never scheduled at all. See §2d. |
| ~~L3~~ | ~~**Risk management is a rename input.**~~ **Closed in round 3 (C3).** `RiscoPorTrade` sizes from equity and, crucially, from the *remaining* daily budget. | `LTrade::maxLote` | Was worse than "no budget": `executarAumento()` divided by an unvalidated stop distance, so a zero stop meant a division by zero on a live position (S3). |
| ~~L4~~ | ~~**Daily cap is not an equity circuit breaker.**~~ **Fixed in round 2 as A3.** `limitePerdaDiariaAtingido()` gates entry on realised cash **plus** open P&L and halts for the day. | `LTrade.mqh` (`limitePerdaDiariaAtingido`, `validarFinanceiro`, `maxLote`) | Round 1 *understated* this. `_perdaMaxima` was not merely sampling the wrong figure — it was never read at all, and `maxLote()` sized from `|_ganhoMaximo|` as if the profit target were capital. See §2b. |
| ~~L5~~ | ~~**Fixed stop distances in points only.**~~ **Closed in round 3 (A4 + C1 + C2).** `MaxSpread`, ATR-scaled stops, and a volatility regime gate. | `LTrade`, `LadinoCore` | All three default to off, so existing configurations are unaffected. |
| ~~L6~~ | ~~**No trade-level journal.**~~ **Closed in round 2 (B1), extended in round 3.** CSV journal, one row per realisation, plus `resultadoRealizado()` reading deal history directly. | `LTrade` | Still open: `stop model` and `reason` columns, which live in `TradeIn` rather than where the realisation is computed. |
| L7 | **Verification harness partly in place.** `tools/verify.py` (7 static checks) runs in GitHub Actions on every push and PR. | repo root, `.github/workflows` | **Still missing the important half:** a headless MetaEditor compile. Static checks cannot tell you the code compiles. |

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
| ~~**A1**~~ | ~~**Magic number + position ownership filter.**~~ **DONE (round 2).** `MagicNumber` input; magic stamped on all 9 send paths; deals and pending orders filtered by symbol+magic; `alterarOrdem` refuses foreign positions. | L1 | Turned out to include account-wide order cancellation — worse than the original entry described. See §2b. |
| ~~**A2**~~ | ~~**Remove the parallel state in `LadinoBase`.**~~ **DONE for `_TipoAtivo`/`_ValorPonto` (round 2).** **Still open:** the `_breakEven*` half — `getBreakEven*` remain split across two classes. | L2 | The completed half was an active bug, not a latent one. `_breakEven*` needs the same treatment but has call sites in `LadinoCore`, so it was deliberately left out of this round's patch. |
| ~~**A3**~~ | ~~**Daily-loss circuit breaker on equity.**~~ **DONE (round 2).** `limitePerdaDiariaAtingido()` values realised cash + open P&L, halts entry, logs once. `maxLote()` now sizes from the loss cap. | L4 | The original entry understated it: the cap was never read *at all*, and the gain target was being used as capital. See §2b and `MARKET-2026.md` §2. |
| ~~**A4**~~ | ~~**Spread / max-slippage guard before entry.**~~ **DONE (round 2).** `MaxSpread` input (points, `0` = off); `spreadAceitavel()` gates `validarFinanceiro()`, so both entry paths are covered; refusal logged once per episode and reset when the spread normalises. | L5 | Placed in `validarFinanceiro()` rather than at the call sites, because it has exactly two callers and both are entries. |

### P1 — verifiability and trust (the actual differentiator)

| ID | Item | Fixes | Notes |
|----|------|-------|-------|
| ~~**B1**~~ | ~~**Trade journal to CSV.**~~ **DONE (round 2).** `MQL5/Files/LadinoBot_<symbol>_<magic>.csv`, `;`-separated, header on first write. One row **per realisation** (so a scaled-out position yields one taxable row per objective): date, symbol, magic, direction, contracts, entry, exit, points, gross, costs, net, GANHO/PERDA. | L6 | Was upgraded before implementation: this is the raw material for the monthly DARF filing (20% IR, DARF 6015, due the last business day of the following month, ~0.33%/day penalty). See `MARKET-2026.md` §4. **Still open:** the `stop model` and `reason` columns the original entry wanted — those live in `TradeIn`, not where the realisation is computed, so they need a separate hook. |
| **B2** | **Publish a demo track record** with the journal as its source of truth. Report growth **and** max drawdown, and state the ratio. | L6, §4.2 | Directly answers the field's #1 trust objection [3][8]. |
| **B3** | **Verification harness + CI.** **Partly done (round 3):** `tools/verify.py` (7 checks) runs in GitHub Actions on push and PR. **Still open:** headless MetaEditor compile (`.mq5` → `.ex5`), which needs a Windows runner and a MetaTrader install. | L7 | The static half found A2b, S1b and four division hazards on its first run. |
| **B4** | **One-page "Verify this yourself"** in the README: how to reproduce a backtest (data source, period, spread/commission, deposit), and what a result does *not* prove. | §4.2 | Cheap credibility with an informed audience. |
| **B5** | **Prop-firm compatibility note** in the README: some firms restrict or ban EAs; the widely-quoted "80% of firms" figure is single-source and unverified; users must check their own terms. | `MARKET-2026.md` §2 | Cheap honesty, prevents a user losing a funded account to a terms violation rather than to a trade. |

### P2 — strategy quality

| ID | Item | Notes |
|----|------|-------|
| ~~**C1**~~ | ~~**Adaptive stops.**~~ **DONE (round 3).** `AtrPeriodo` + `AtrMultiplicador`, computed from price history rather than an indicator handle. Default off. | L5 | Objective distances are still fixed points; the stop is what matters most and is now scalable. |
| ~~**C2**~~ | ~~**Regime gate.**~~ **DONE (round 3).** `FiltroVolatilidade` blocks entries when ATR exceeds N× its own average, on both entry paths. Default off. | L5 | A volatility gate only; a trend-regime gate is still open. |
| ~~**C3**~~ | ~~**`ENUM_RISCO` made real.**~~ **DONE (round 3).** `RiscoPorTrade`: `allowed = min(configured, equity-risk, remaining daily budget)`. Default off. | L3 | Verified against nine adversarial sizing cases including zero stop, zero point value and an exhausted budget. |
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
- Market evidence from the sources cited in §4 and in `MARKET-2026.md`, retrieved 2 December 2026.
- **Round-2 additions:**
  - every declared private/protected member of each class scanned for **every reference**, to
    separate "used elsewhere" from "written once and never read" — this is what proved A3;
  - every `OrderSend` site enumerated mechanically and each one checked for a magic stamp
    afterwards, rather than eyeballing the diff;
  - byte framing (BOM + CRLF/LF) compared against `HEAD` for all four touched files after every
    edit; `LadinoBot.mq5` is UTF-16+CRLF while `LadinoBotTest.mq5` is UTF-8+LF, so the patchers
    normalise to LF for anchor matching and restore each file's own endings on write;
  - each patch script asserts its anchor occurs **exactly once** and aborts without writing
    otherwise.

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

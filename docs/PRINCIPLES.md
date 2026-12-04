# Principles, Standards and Governance

**Applies to:** `presscafe/LadinoBot-AI`
**Status:** binding on contributions. Where this document and convenience disagree, this document wins.

This is a trading system that handles other people's money decisions. It is written for a market
where the measured base rate of participant loss is very high (see `MARKET-2026.md` §3). That
context is why the rules below are strict, and why several of them exist to prevent the project
from doing things that would be profitable for the maintainers and harmful for users.

---

## 1. The governing commitment

> **The software will not be described as more than it has been shown to be.**

Every other principle here is a consequence of that sentence. It rules out the entire standard
playbook of this industry — backtests presented as track records, "AI" branding with no model,
drawdowns omitted from marketing — not because those things are illegal, but because they
transfer risk from the seller to someone less able to bear it.

Four practical tests. A change fails review if it fails any of them.

1. **Could a user lose money because of a claim we made?** If yes, the claim must be evidenced
   or removed.
2. **Does this make a control look active when it is not?** Off-by-default protections must be
   labelled as off-by-default.
3. **Would we be comfortable if the user read the source?** It is open source. They can.
4. **Does this value the user's capital above our convenience?** Defaults, error handling and
   documentation all encode an answer to this question.

---

## 2. Standards this project follows

| Domain | Standard | How it applies here |
|---|---|---|
| Software quality | ISO/IEC 25010 (product quality model) | Functional correctness and reliability are treated as *safety* properties, not features |
| Risk management | ISO 31000 | Controls are identified, and their failure modes documented rather than assumed away |
| Information security | ISO/IEC 27001 (principles) | Least privilege in code; no network calls; no credentials; no obfuscation |
| Security engineering | OWASP ASVS (input validation, error handling) | Every external value is validated at the boundary; failures are closed, not open |
| Accessibility | WCAG 2.2 (where a UI is produced) | Chart objects carry readable labels; colour is never the only signal |
| Licensing | GPL-3.0 | As shipped; contributions are inbound under the same terms |
| Financial conduct | IOSCO *Principles for Financial Benchmarks* (spirit) and general fair-dealing duties | No performance claims without a reproducible basis; no implied guarantee |
| Data protection | GDPR principles (lawfulness, minimisation, storage limitation) | The EA writes only trade records it needs, locally, and calls no external service |

**Islamic finance principles, applied as universal ethical norms** — stated here in plain
non-religious terms because they are good engineering rules regardless of anyone's beliefs:

- **No uncertainty sold as certainty.** A backtest is not a forecast. State the distinction every
  time a number is presented.
- **No hidden terms.** Costs, brokerage, slippage and taxes are documented, not buried. The
  Brazilian day-trade tax position is stated in the README because omitting it would flatter
  every result.
- **No excessive leverage or speculation dressed as investment.** Position sizing defaults are
  conservative, and the tool refuses to size from a profit target (that was defect A3).
- **Risk is shared, not transferred.** The maintainer does not sell signals, does not manage
  funds, and takes no performance fee. There is no arrangement in which the project profits while
  the user bears the loss alone.
- **Transparency over marketing.** Source is open, the audit is public, and defects stay in the
  changelog after they are fixed.

---

## 3. Non-negotiable engineering rules

1. **Fail closed.** If a value cannot be validated — tick size, stop distance, point value,
   history availability — the system must decline to trade rather than guess. Section 2d of
   `AUDIT.md` records four occasions where this was violated.
2. **One source of truth per setting.** A setting is stored once and read from that one place.
   Two variables with the same meaning differing only in capitalisation caused two of the most
   serious defects in this repository's history (A2, A2b).
3. **Every parameter must be observable.** If an input does not change behaviour, it is a lie in
   the UI. `tools/verify.py` enforces this by checking that every `input` reaches a setter.
4. **Every order carries an identity.** No `OrderSend` without a magic number, and no filterless
   loop over account orders. A strategy must never touch work it does not own.
5. **Risk limits are enforced, not displayed.** A configured loss cap that is never read is worse
   than no cap, because it manufactures false confidence.
6. **Nothing leaves the machine.** No network calls, no telemetry, no DLL imports. `WebRequest` is
   not used and must not be introduced without a written threat model.
7. **No obfuscation, ever.** The source is the product. A compiled `.ex5` may be distributed, but
   only from source in this repository.

---

## 4. Claims policy

**Permitted:**

- Statements about what the code does, verifiable by reading it.
- Backtests **with full specification** — data source, period, spread, commission, deposit,
  and the drawdown, not just the return.
- Statements about limitations, and about the base rate of participant loss.

**Not permitted:**

- Any expected return, win rate, or profit factor presented as a forecast.
- Any implied guarantee, or any implication that automation converts a losing base rate into a
  winning one.
- "AI" or similar branding in the absence of a model, or in the presence of one that has not been
  validated out of sample.
- Selective reporting: a return without its drawdown, a win rate without its payoff ratio.

---

## 5. How this is enforced

| Mechanism | What it catches |
|---|---|
| `tools/verify.py` in CI | resolution errors, member shadowing, unwired inputs, unguarded division, magic-less sends, mixed line endings |
| Patch scripts with anchor assertions | silent divergence between the code and its documented change history |
| This document, in review | claims the tooling cannot evaluate |
| The MetaEditor compile gate | everything the static checks cannot prove |

That last row is the honest gap. **The static tooling cannot tell you the code compiles**, and a
green CI badge on this repository does not mean the Expert Advisor builds. Until a headless
compile runs in CI, the compile is a manual gate and every release note must say so.

---

## 6. Cost and access

A deliberate constraint: the project uses **only free resources** — GitHub for source and CI,
standard-library Python for tooling, no paid services, no API keys, no hosted dependencies. This
is not thrift for its own sake. A tool that costs nothing to fork is a tool that can be improved
by anyone, including people who could not buy a licence, and that is the only mechanism by which
work like this reaches beyond the people who already have capital.

---

## 7. What this project will not do

- Sell signals.
- Manage money.
- Take performance fees or profit shares.
- Operate on anyone's funded account under this repository's name.
- Present a backtest as evidence of future results.

These are refusals, not gaps. They are the reason the rest of the document can be trusted.

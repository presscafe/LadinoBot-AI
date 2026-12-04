#!/usr/bin/env python3
"""Security and robustness hardening.

Deep audit found four classes of defect that can lose money without any
warning. All are defensive: none change behaviour when the inputs are sane.

S1 -- division by zero when the tick size is unavailable
    `MathMod(preco, tickMinimo)` appears at 29 sites and `tickMinimo` comes
    from SYMBOL_TRADE_TICK_SIZE, which returns 0 until symbol data is
    synchronised (first ticks on a fresh chart, weekend start, a broker
    hiccup). `MathMod(x, 0)` is undefined; the computed price becomes
    garbage and the order is sent at a nonsense level or rejected.
    Fix: sanitise the tick size once, in a helper that returns a safe value.

S2 -- division by zero in position sizing
    `MathFloor(riscoDia / (sl * _valorPonto))` divides by zero when either
    the stop distance or the point value is 0 -- both are user inputs and
    both default sensibly but neither is validated.
    Fix: guard, log, and fail closed (return 0 lots = no trade).

S3 -- division by zero in `executarAumento`
    `volumeLocal = MathFloor(pontos / sl)` with `sl` derived from a user
    input plus a stop extra. Zero stop distance => division by zero => the
    EA either crashes the tick or sizes a nonsense position.
    Fix: guard and skip the increase.

S4 -- hardcoded 100-point take profit in progressive risk
    `this.venderTP(volumeTP, _precoCompra + 100)` invents a 100-point target
    out of nowhere. On WIN that is R$20/contract; on another instrument it
    is meaningless. It is also inconsistent with the user's configured
    objectives.
    Fix: make it an input with a documented default, so the promise the
    README makes ("uses profit achieved to increase Stop Loss") is
    controllable rather than hidden.
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

LT = "Include/LadinoBot/Trade/LTrade.mqh"
TI = "Include/LadinoBot/Trade/TradeIn.mqh"
UT = "Include/LadinoBot/Utils.mqh"
MSG = "Include/LadinoBot/Languages/en.mqh"
EX = "Experts/LadinoBot.mq5"
EX_T = "Experts/LadinoBotTest.mq5"

EDITS = {}


def add(relpath, old, new):
    EDITS.setdefault(relpath, []).append((old, new))


# ---------------------------------------------------------------- S1 -------
# A single safe tick-size accessor on LTrade, used by every money path.
# Public, not private: the same unsafe read exists in TradeIn, TradeOut and
# LadinoBase, and they all inherit from LTrade.
add(
    LT,
    "      bool spreadAceitavel();             // A4: entry spread guard\n",
    "      bool spreadAceitavel();             // A4: entry spread guard\n"
    "      double tickSeguro();                // S1: SYMBOL_TRADE_TICK_SIZE can be 0\n",
)

add(
    LT,
    "// A4: a fixed point-based stop assumes a normal spread.",
    "// S1: SYMBOL_TRADE_TICK_SIZE returns 0 until the symbol is synchronised\n"
    "// (a fresh chart, a weekend, a broker hiccup). Every price-normalising\n"
    "// path does MathMod(preco, tickMinimo), which is undefined at 0 and\n"
    "// silently produces a garbage price. Return a value that cannot divide\n"
    "// by zero: the point size, then _Point, then 1.\n"
    "double LTrade::tickSeguro() {\n"
    "   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);\n"
    "   if(tick > 0)\n"
    "      return tick;\n"
    "   double ponto = SymbolInfoDouble(_Symbol, SYMBOL_POINT);\n"
    "   if(ponto > 0)\n"
    "      return ponto;\n"
    "   return 1;\n"
    "}\n"
    "\n"
    "// A4: a fixed point-based stop assumes a normal spread.",
)

# Replace every unsafe tick read in LTrade with the helper. These lines are
# repeated per money path, so this one is a counted bulk replace rather than a
# single-occurrence anchor: the count is asserted so a refactor cannot silently
# skip a site.
TICK_OLD = [
    "   double tickMinimo = SymbolInfoDouble(Symbol(), SYMBOL_TRADE_TICK_SIZE);\n",
    "   double tickMinimo = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);\n",
]
TICK_NEW = "   double tickMinimo = tickSeguro();   // S1\n"
TICK_EXPECTED = {"Symbol()": 12, "_Symbol": 1}   # asserted; update deliberately if sites change
BULK = {}


def add_bulk(relpath, old, new, expected):
    BULK.setdefault(relpath, []).append((old, new, expected))

# ---------------------------------------------------------------- S2 -------
add(
    LT,
    "      double riscoDia = MathAbs(_perdaMaxima);\n"
    "      if (riscoDia <= 0)\n"
    "         return MathAbs(lot);   // no loss limit configured: size unchanged\n"
    "      double maxlot = MathFloor( riscoDia / (sl * _valorPonto) );\n"
    "      return (lot > maxlot) ? maxlot : lot;\n",
    "      double riscoDia = MathAbs(_perdaMaxima);\n"
    "      if (riscoDia <= 0)\n"
    "         return MathAbs(lot);   // no loss limit configured: size unchanged\n"
    "      // S2: sl and _valorPonto are user inputs; either can be 0. Dividing\n"
    "      // by zero here would produce an infinite lot size, so fail closed.\n"
    "      double riscoPorContrato = sl * _valorPonto;\n"
    "      if (riscoPorContrato <= 0) {\n"
    "         escreverLog(MSG_INVALID_RISK_INPUT);\n"
    "         return 0;\n"
    "      }\n"
    "      double maxlot = MathFloor( riscoDia / riscoPorContrato );\n"
    "      if (maxlot < 0)\n"
    "         maxlot = 0;\n"
    "      return (lot > maxlot) ? maxlot : lot;\n",
)

# ---------------------------------------------------------------- S3 -------
add(
    TI,
    "      double pontos = this.posicaoPontoEmAberto(precoSR);\n"
    "      volumeLocal = MathFloor(pontos / sl);\n"
    "   }\n"
    "   if (volumeLocal > 0) {\n",
    "      double pontos = this.posicaoPontoEmAberto(precoSR);\n"
    "      // S3: sl is derived from a user input plus a stop extra and can be 0.\n"
    "      if (sl <= 0) {\n"
    "         escreverLog(MSG_INVALID_RISK_INPUT);\n"
    "         ultimaLT = _t1VelaAtual.tempo;\n"
    "         return false;\n"
    "      }\n"
    "      volumeLocal = MathFloor(pontos / sl);\n"
    "   }\n"
    "   if (volumeLocal > 0) {\n",
)

# ---------------------------------------------------------------- S4 -------
add(
    TI,
    "            if (getGestaoRisco() == RISCO_PROGRESSIVO) {\n"
    "               double volumeTP = MathAbs(this.getVolume());\n"
    "               this.venderTP(volumeTP, _precoCompra + 100);\n",
    "            if (getGestaoRisco() == RISCO_PROGRESSIVO) {\n"
    "               double volumeTP = MathAbs(this.getVolume());\n"
    "               this.venderTP(volumeTP, _precoCompra + getProgressivoAlvo());   // S4\n",
)
add(
    TI,
    "            if (getGestaoRisco() == RISCO_PROGRESSIVO) {\n"
    "               double volumeTP = MathAbs(this.getVolume());\n"
    "               this.comprarTP(volumeTP, _precoVenda - 100);\n",
    "            if (getGestaoRisco() == RISCO_PROGRESSIVO) {\n"
    "               double volumeTP = MathAbs(this.getVolume());\n"
    "               this.comprarTP(volumeTP, _precoVenda - getProgressivoAlvo());   // S4\n",
)

# ------------------------------------------------- S4: the new setting ----
# Mirrors LTExtra exactly: member on LadinoCore, accessor pair, input, wiring.
LC = "Include/LadinoBot/LadinoCore.mqh"
add(LC,
    "      double            _LTExtra;\n",
    "      double            _LTExtra;\n"
    "      double            _ProgressivoAlvo;   // S4: progressive-risk take-profit distance\n")
add(LC,
    "      double getLTExtra();\n      void setLTExtra(double value);\n",
    "      double getLTExtra();\n      void setLTExtra(double value);\n"
    "      double getProgressivoAlvo();\n      void setProgressivoAlvo(double value);   // S4\n")
add(LC,
    "   _LTExtra = 0;\n",
    "   _LTExtra = 0;\n"
    "   _ProgressivoAlvo = 100;   // S4: preserves the old hardcoded behaviour\n")
add(LC,
    "void LadinoCore::setLTExtra(double value) {\n   _LTExtra = value;\n}\n",
    "void LadinoCore::setLTExtra(double value) {\n   _LTExtra = value;\n}\n"
    "\n"
    "// S4\n"
    "double LadinoCore::getProgressivoAlvo() {\n   return _ProgressivoAlvo;\n}\n"
    "\n"
    "void LadinoCore::setProgressivoAlvo(double value) {\n"
    "   _ProgressivoAlvo = (value > 0) ? value : 100;\n"
    "}\n")

for _ex in (EX, EX_T):
    add(_ex,
        "input double            LTExtra = 10;                                   // Trendline Extra",
        "input double            LTExtra = 10;                                   // Trendline Extra\n"
        "input double            ProgressivoAlvo = 100;                          // Progressive risk target (points)")
    add(_ex,
        "   _ladinoBot.setLTExtra(LTExtra);",
        "   _ladinoBot.setLTExtra(LTExtra);\n"
        "   _ladinoBot.setProgressivoAlvo(ProgressivoAlvo);   // S4")

# ---------------------------------------------------------------- messages --
add(
    MSG,
    'const string MSG_JOURNAL_FAIL = "Trade journal %s could not be opened (error %d): this trade is missing from the CSV";\n',
    'const string MSG_JOURNAL_FAIL = "Trade journal %s could not be opened (error %d): this trade is missing from the CSV";\n'
    'const string MSG_INVALID_RISK_INPUT = "Trade skipped: the stop distance or point value is zero, so position size cannot be computed";\n',
)


for _old, _key in zip(TICK_OLD, ("Symbol()", "_Symbol")):
    add_bulk(LT, _old, TICK_NEW, TICK_EXPECTED[_key])

# TradeIn / TradeOut / LadinoBase inherit tickSeguro() from LTrade.
add_bulk("Include/LadinoBot/Trade/TradeIn.mqh",
         "   double tickMinimo = SymbolInfoDouble(Symbol(), SYMBOL_TRADE_TICK_SIZE);\n",
         TICK_NEW, 1)
add_bulk("Include/LadinoBot/Trade/TradeOut.mqh",
         "   double tickMinimo = SymbolInfoDouble(Symbol(), SYMBOL_TRADE_TICK_SIZE);\n",
         TICK_NEW, 1)
add_bulk("Include/LadinoBot/LadinoBase.mqh",
         "   double tickMinimo = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);\n",
         TICK_NEW, 1)

def encoding_of(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return "utf-8-sig"
    return "utf-8"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    failures, plan = [], []
    for rel in set(list(EDITS) + list(BULK)):
        raw = (ROOT / rel).read_bytes()
        enc = encoding_of(raw)
        text = raw.decode(enc)
        crlf = "\r\n" in text
        flat = text.replace("\r\n", "\n")
        for old, new in EDITS.get(rel, []):
            old_n, new_n = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
            n = flat.count(old_n)
            if n != 1:
                failures.append(f"{rel}: anchor found {n}x -> {old_n.strip().splitlines()[0][:70]!r}")
                continue
            flat = flat.replace(old_n, new_n, 1)
        for old, new, expected in BULK.get(rel, []):
            old_n, new_n = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
            n = flat.count(old_n)
            if n != expected:
                failures.append(f"{rel}: bulk anchor found {n}x, expected {expected} -> {old_n.strip()[:60]!r}")
                continue
            flat = flat.replace(old_n, new_n)
        plan.append((rel, enc, crlf, raw, flat.replace("\n", "\r\n") if crlf else flat))

    if failures:
        print("ABORTED -- no files written")
        for f in failures:
            print("  x " + f)
        return 1

    total = sum(len(v) for v in EDITS.values()) + sum(len(v) for v in BULK.values())
    if args.dry_run:
        print(f"dry-run OK: {total} edits across {len(EDITS)} files")
        return 0

    for rel, enc, crlf, raw, text in plan:
        out = text.encode(enc)
        if enc == "utf-16" and out[:2] != raw[:2]:
            print(f"ABORTED -- {rel}: BOM would change")
            return 1
        (ROOT / rel).write_bytes(out)

    print(f"applied {total} edits across {len(EDITS)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())

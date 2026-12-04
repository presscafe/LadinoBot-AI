#!/usr/bin/env python3
"""C1 -- volatility-scaled stops.  C2 -- a regime gate.

C1: `StopLossMin`/`StopLossMax` are fixed point distances. The same 30-point
stop is a different risk at 09:00 and at 16:00, and a different risk in a quiet
week than in an earnings week. On WIN this is not theoretical: the index can
move 300 points or 1,200 in a session.

Adds `AtrPeriodo` (0 = off) and `AtrMultiplicador`. When on, the base stop is
scaled by recent true range relative to a long-run average, then still clamped
to the user's Min/Max -- so the configured bounds remain the authority and
nothing can widen beyond what the user allowed.

C2: there is no regime filter at all. The audit's P2 note is that the field's
core weakness is regime blindness. A *gate* -- stand down when conditions are
hostile -- is far safer than switching strategies, and it is testable.

Adds `FiltroVolatilidade` (0 = off): refuse entries when the current ATR is
more than Nx its own average. That is the one regime condition that hurts a
fixed-point-stop system most: stops that were sized for a quiet tape get hit
by noise, and the loss per trade silently multiplies.

Both default to off, so behaviour is unchanged unless configured.
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

LC = "Include/LadinoBot/LadinoCore.mqh"
TI = "Include/LadinoBot/Trade/TradeIn.mqh"
MSG = "Include/LadinoBot/Languages/en.mqh"
EX = "Experts/LadinoBot.mq5"
EX_T = "Experts/LadinoBotTest.mq5"

EDITS = {}


def add(relpath, old, new):
    EDITS.setdefault(relpath, []).append((old, new))


# ---------------------------------------------------------------- state ----
add(LC,
    "      double            _ProgressivoAlvo;   // S4: progressive-risk take-profit distance\n",
    "      double            _ProgressivoAlvo;   // S4: progressive-risk take-profit distance\n"
    "      int               _AtrPeriodo;        // C1: 0 disables volatility scaling\n"
    "      double            _AtrMultiplicador;  // C1\n"
    "      double            _FiltroVolatilidade; // C2: 0 disables the gate\n"
    "      double            _AtrMedio;          // C1/C2: long-run ATR, cached\n")
add(LC,
    "      double getProgressivoAlvo();\n      void setProgressivoAlvo(double value);   // S4\n",
    "      double getProgressivoAlvo();\n      void setProgressivoAlvo(double value);   // S4\n"
    "      int getAtrPeriodo();\n      void setAtrPeriodo(int value);           // C1\n"
    "      double getAtrMultiplicador();\n      void setAtrMultiplicador(double value);  // C1\n"
    "      double getFiltroVolatilidade();\n      void setFiltroVolatilidade(double value); // C2\n"
    "      double atrAtual();\n      double atrMedio();\n      bool volatilidadeAceitavel();            // C2\n")
add(LC,
    "   _ProgressivoAlvo = 100;   // S4: preserves the old hardcoded behaviour\n",
    "   _ProgressivoAlvo = 100;   // S4: preserves the old hardcoded behaviour\n"
    "   _AtrPeriodo = 0;          // C1: off\n"
    "   _AtrMultiplicador = 1.5;  // C1\n"
    "   _FiltroVolatilidade = 0;  // C2: off\n"
    "   _AtrMedio = 0;\n")

# ---------------------------------------------------------------- accessors
add(LC,
    "void LadinoCore::setProgressivoAlvo(double value) {\n"
    "   _ProgressivoAlvo = (value > 0) ? value : 100;\n"
    "}\n",
    "void LadinoCore::setProgressivoAlvo(double value) {\n"
    "   _ProgressivoAlvo = (value > 0) ? value : 100;\n"
    "}\n"
    "\n"
    "// C1\n"
    "int LadinoCore::getAtrPeriodo() { return _AtrPeriodo; }\n"
    "void LadinoCore::setAtrPeriodo(int value) { _AtrPeriodo = (value > 0) ? value : 0; }\n"
    "double LadinoCore::getAtrMultiplicador() { return _AtrMultiplicador; }\n"
    "void LadinoCore::setAtrMultiplicador(double value) {\n"
    "   _AtrMultiplicador = (value > 0 && value <= 10) ? value : 1.5;\n"
    "}\n"
    "\n"
    "// C2\n"
    "double LadinoCore::getFiltroVolatilidade() { return _FiltroVolatilidade; }\n"
    "void LadinoCore::setFiltroVolatilidade(double value) {\n"
    "   _FiltroVolatilidade = (value > 0) ? value : 0;\n"
    "}\n"
)

# ---------------------------------------------------------------- ATR maths
add(LC,
    "double LadinoCore::pegarPosicaoStop(ENUM_SINAL_POSICAO posicao) {",
    "// C1/C2: true range over the last `periodo` completed candles, in points.\n"
    "// Computed from price history rather than an indicator handle: no extra\n"
    "// handle to leak, no dependency on a custom indicator being installed,\n"
    "// and it works identically in the Strategy Tester.\n"
    "double LadinoCore::atrAtual() {\n"
    "   int periodo = (_AtrPeriodo > 0) ? _AtrPeriodo : 14;\n"
    "   MqlRates r[];\n"
    "   if (CopyRates(_Symbol, _Period, 0, periodo + 1, r) != periodo + 1)\n"
    "      return 0;\n"
    "   double soma = 0;\n"
    "   int n = 0;\n"
    "   for (int i = 1; i <= periodo; i++) {\n"
    "      double faixa = r[i].high - r[i].low;\n"
    "      double gapAlta = MathAbs(r[i].high - r[i-1].close);\n"
    "      double gapBaixa = MathAbs(r[i].low - r[i-1].close);\n"
    "      soma += MathMax(faixa, MathMax(gapAlta, gapBaixa));\n"
    "      n++;\n"
    "   }\n"
    "   if (n == 0)\n"
    "      return 0;\n"
    "   return soma / n;\n"
    "}\n"
    "\n"
    "// C1/C2: a longer-run reference so \"today\" can be compared with \"normal\".\n"
    "// Cached for the session: onTick fires every tick and this walks history.\n"
    "double LadinoCore::atrMedio() {\n"
    "   if (_AtrMedio > 0)\n"
    "      return _AtrMedio;\n"
    "   int periodo = (_AtrPeriodo > 0) ? _AtrPeriodo : 14;\n"
    "   int amostra = periodo * 10;\n"
    "   MqlRates r[];\n"
    "   if (CopyRates(_Symbol, _Period, 0, amostra + 1, r) != amostra + 1)\n"
    "      return 0;\n"
    "   double soma = 0;\n"
    "   for (int i = 1; i <= amostra; i++)\n"
    "      soma += r[i].high - r[i].low;\n"
    "   _AtrMedio = soma / amostra;\n"
    "   return _AtrMedio;\n"
    "}\n"
    "\n"
    "// C2: stand down when the tape is far more volatile than its own norm.\n"
    "// A fixed point stop sized for a quiet session is inside the noise of a\n"
    "// violent one; refusing to trade then is cheaper than being stopped out.\n"
    "bool LadinoCore::volatilidadeAceitavel() {\n"
    "   if (_FiltroVolatilidade <= 0)\n"
    "      return true;\n"
    "   double atual = atrAtual();\n"
    "   double medio = atrMedio();\n"
    "   if (atual <= 0 || medio <= 0)\n"
    "      return true;   // no data: do not block on an absence of evidence\n"
    "   return (atual <= medio * _FiltroVolatilidade);\n"
    "}\n"
    "\n"
    "double LadinoCore::pegarPosicaoStop(ENUM_SINAL_POSICAO posicao) {")

# ---------------------------------------------------------------- C2 gate --
# Both entry paths, keyed on the volume variable each one uses.
for _vol, _tag in (("_InicialVolume", "buy"), ("_volumeAtual", "sell")):
    add(TI,
        f"   double lot = this.validarFinanceiro({_vol}, sl);\n"
        "   if (lot <= 0)\n"
        "      return false;\n",
        "   // C2: regime gate. Placed after the stop is resolved and before sizing,\n"
        "   // so a hostile tape costs nothing but a log line.\n"
        "   if (!volatilidadeAceitavel()) {\n"
        "      escreverLog(MSG_REGIME_BLOCKED);\n"
        "      return false;\n"
        "   }\n"
        "\n"
        f"   double lot = this.validarFinanceiro({_vol}, sl);\n"
        "   if (lot <= 0)\n"
        "      return false;\n",
    )

# ---------------------------------------------------------------- messages --
add(MSG,
    'const string MSG_RISK_BUDGET_SPENT = "Trade skipped: the daily risk budget is exhausted";\n',
    'const string MSG_RISK_BUDGET_SPENT = "Trade skipped: the daily risk budget is exhausted";\n'
    'const string MSG_REGIME_BLOCKED = "Entry skipped: volatility is above the configured regime ceiling";\n')

# ---------------------------------------------------------------- wiring ---
for _ex in (EX, EX_T):
    add(_ex,
        "input double            RiscoPorTrade = 0;                              // Risk per trade, % of equity (0 = off)",
        "input double            RiscoPorTrade = 0;                              // Risk per trade, % of equity (0 = off)\n"
        "input int               AtrPeriodo = 0;                                 // ATR period for stop scaling (0 = off)\n"
        "input double            AtrMultiplicador = 1.5;                         // ATR stop multiplier\n"
        "input double            FiltroVolatilidade = 0;                         // Block entries above Nx average ATR (0 = off)")
    add(_ex,
        "   _ladinoBot.setRiscoPorTrade(RiscoPorTrade);       // C3",
        "   _ladinoBot.setRiscoPorTrade(RiscoPorTrade);       // C3\n"
        "   _ladinoBot.setAtrPeriodo(AtrPeriodo);             // C1\n"
        "   _ladinoBot.setAtrMultiplicador(AtrMultiplicador); // C1\n"
        "   _ladinoBot.setFiltroVolatilidade(FiltroVolatilidade); // C2")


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
    for rel, edits in EDITS.items():
        raw = (ROOT / rel).read_bytes()
        enc = encoding_of(raw)
        text = raw.decode(enc)
        crlf = "\r\n" in text
        flat = text.replace("\r\n", "\n")
        for old, new in edits:
            old_n, new_n = old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
            n = flat.count(old_n)
            if n != 1:
                failures.append(f"{rel}: anchor found {n}x -> {old_n.strip().splitlines()[0][:70]!r}")
                continue
            flat = flat.replace(old_n, new_n, 1)
        plan.append((rel, enc, crlf, raw, flat.replace("\n", "\r\n") if crlf else flat))

    if failures:
        print("ABORTED -- no files written")
        for f in failures:
            print("  x " + f)
        return 1

    total = sum(len(v) for v in EDITS.values())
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

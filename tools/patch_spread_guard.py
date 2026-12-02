#!/usr/bin/env python3
"""A4 -- spread guard on entry.

The EA enters at market (`comprar`/`vender` with `comprarForcado`/`venderForcado`
retrying) and never looks at the spread. On WIN, where the tick is 5 points
(R$1.00 per contract), a spread that widens around the open or on a news print
changes the cost of the trade materially -- and `StopLossMin`/`StopLossMax` are
fixed point distances that assume a normal spread.

This adds `MaxSpread` (in points) and refuses entry above it, in
`validarFinanceiro()` -- the single funnel both `inicializarCompra()` and
`inicializarVenda()` pass through.

`MaxSpread = 0` disables the check, preserving existing behaviour for anyone who
does not set it.
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

LT = "Include/LadinoBot/Trade/LTrade.mqh"
EX = "Experts/LadinoBot.mq5"
EX_T = "Experts/LadinoBotTest.mq5"
MSG = "Include/LadinoBot/Languages/en.mqh"

EDITS = {}


def add(relpath, old, new):
    EDITS.setdefault(relpath, []).append((old, new))


# --- state + accessors -----------------------------------------------------
add(
    LT,
    "      double _stopLoss;\n      protected:\n",
    "      double _stopLoss;\n"
    "      double _maxSpread;             // A4: 0 disables the check\n"
    "      protected:\n",
)
add(
    LT,
    "      double getStopLoss();\n",
    "      double getStopLoss();\n"
    "      double getMaxSpread();          // A4\n"
    "      void setMaxSpread(double pontos);   // A4\n",
)

# constructor
add(
    LT,
    "   _magic = 0;                     // A1: 0 == match nothing\n}",
    "   _magic = 0;                     // A1: 0 == match nothing\n"
    "   _maxSpread = 0;                 // A4: disabled by default\n}",
)

# --- the guard -------------------------------------------------------------
add(
    LT,
    "double LTrade::validarFinanceiro(double lot, double sl) {\n"
    "   if (limitePerdaDiariaAtingido()) {\n",
    "// A4: a fixed point-based stop assumes a normal spread. On WIN a spread that\n"
    "// widens around the open or on a news print costs several points per contract,\n"
    "// which is a meaningful fraction of a 30-50 point stop.\n"
    "bool LTrade::spreadAceitavel() {\n"
    "   if (_maxSpread <= 0)\n"
    "      return true;                    // check disabled\n"
    "   long spreadAtual = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);\n"
    "   if((double)spreadAtual <= _maxSpread)\n"
    "      return true;\n"
    "   if(!_spreadAvisado) {\n"
    "      _spreadAvisado = true;\n"
    "      escreverLog(StringFormat(MSG_SPREAD_TOO_WIDE, (int)spreadAtual, (int)_maxSpread));\n"
    "   }\n"
    "   return false;\n"
    "}\n"
    "\n"
    "double LTrade::validarFinanceiro(double lot, double sl) {\n"
    "   if (!spreadAceitavel())\n"
    "      return 0;\n"
    "   _spreadAvisado = false;             // reset once the spread normalises\n"
    "   if (limitePerdaDiariaAtingido()) {\n",
)

# the "logged once" flag lives beside the daily-loss flag
add(
    LT,
    "      ulong  _magic;                 // A1: identity on the book\n",
    "      ulong  _magic;                 // A1: identity on the book\n"
    "      bool   _spreadAvisado;         // A4: log the refusal once per episode\n",
)
add(
    LT,
    "      bool limitePerdaDiariaAtingido();   // A3: daily-loss circuit breaker\n",
    "      bool limitePerdaDiariaAtingido();   // A3: daily-loss circuit breaker\n"
    "      bool spreadAceitavel();             // A4: entry spread guard\n",
)
add(
    LT,
    "   _maxSpread = 0;                 // A4: disabled by default\n}",
    "   _maxSpread = 0;                 // A4: disabled by default\n"
    "   _spreadAvisado = false;\n}",
)

# accessors with the other parameter accessors
add(
    LT,
    "ulong LTrade::getMagic() {\n   return _magic;\n}\n",
    "ulong LTrade::getMagic() {\n   return _magic;\n}\n"
    "\n"
    "// A4\n"
    "double LTrade::getMaxSpread() {\n   return _maxSpread;\n}\n"
    "\n"
    "void LTrade::setMaxSpread(double pontos) {\n   _maxSpread = pontos;\n}\n",
)

# --- input + wiring --------------------------------------------------------
for _ex in (EX, EX_T):
    add(
        _ex,
        "input int               PerdaMaxima = -30;                              // Daily Max Loss",
        "input int               PerdaMaxima = -30;                              // Daily Max Loss\n"
        "input int               MaxSpread = 0;                                  // Max spread in points (0 = off)",
    )
    add(
        _ex,
        "   _ladinoBot.setMagic((ulong)MagicNumber);   // A1",
        "   _ladinoBot.setMagic((ulong)MagicNumber);   // A1\n"
        "   _ladinoBot.setMaxSpread(MaxSpread);        // A4",
    )

# --- message ---------------------------------------------------------------
add(
    MSG,
    'const string MSG_NOT_OWN_POSITION = "Ignoring position %s: it does not carry this EA\'s magic number";\n',
    'const string MSG_NOT_OWN_POSITION = "Ignoring position %s: it does not carry this EA\'s magic number";\n'
    'const string MSG_SPREAD_TOO_WIDE = "Entry skipped: spread %d points exceeds the %d point limit";\n',
)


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

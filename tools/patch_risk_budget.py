#!/usr/bin/env python3
"""C3 -- make per-trade risk a real percentage of equity.

`ENUM_RISCO` has promised `RISCO_PROGRESSIVO` since the first release, and the
audit recorded L3 as "risk management is a rename input": there was no per-trade
risk budget and no equity-based sizing at all. Position size came from
`InicialVolume` alone.

This adds `RiscoPorTrade` (percent of equity, 0 = off, default 0 so nothing
changes for existing users) and lets it compose with A3's daily cap:

    allowed = min( configured lot,
                   lot that risks RiscoPorTrade% of equity,
                   lot that risks the remaining daily-loss budget )

The third term is the one that matters. A3 caps a *single* trade at the whole
daily limit; that is a blast radius, not a budget. With C3 on, sizing accounts
for what the day has already lost, so the EA does not spend its whole remaining
allowance on one entry.

Also adds the two live surfaces B2 needs, computed once in onTimer because
onTick fires every tick and these enumerate deal history:

  * `precoPosicaoEmAberto()` -- open P&L (already existed, now cached)
  * `resultadoRealizado()`   -- closed P&L for the day, from deal history
  * `riscoConsumido()`       -- how much of the daily budget is spent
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


# ---------------------------------------------------------------- state ----
add(
    LT,
    "      double _maxSpread;             // A4: 0 disables the check\n",
    "      double _maxSpread;             // A4: 0 disables the check\n"
    "      double _riscoPorTrade;         // C3: percent of equity, 0 = off\n",
)
add(
    LT,
    "      double getMaxSpread();          // A4\n      void setMaxSpread(double pontos);   // A4\n",
    "      double getMaxSpread();          // A4\n      void setMaxSpread(double pontos);   // A4\n"
    "      double getRiscoPorTrade();      // C3\n      void setRiscoPorTrade(double pct);  // C3\n",
)
add(
    LT,
    "   _spreadAvisado = false;\n}",
    "   _spreadAvisado = false;\n"
    "   _riscoPorTrade = 0;             // C3: off by default\n}",
)

# ---------------------------------------------------------------- accessors
add(
    LT,
    "void LTrade::setMaxSpread(double pontos) {\n   _maxSpread = pontos;\n}\n",
    "void LTrade::setMaxSpread(double pontos) {\n   _maxSpread = pontos;\n}\n"
    "\n"
    "// C3\n"
    "double LTrade::getRiscoPorTrade() {\n   return _riscoPorTrade;\n}\n"
    "\n"
    "void LTrade::setRiscoPorTrade(double pct) {\n"
    "   _riscoPorTrade = (pct > 0 && pct <= 100) ? pct : 0;\n"
    "}\n",
)

# ---------------------------------------------------------------- sizing ----
# Replace the tail of maxLote with a three-way minimum.
add(
    LT,
    "      double maxlot = MathFloor( riscoDia / riscoPorContrato );\n"
    "      if (maxlot < 0)\n"
    "         maxlot = 0;\n"
    "      return (lot > maxlot) ? maxlot : lot;\n",
    "      double maxlot = MathFloor( riscoDia / riscoPorContrato );\n"
    "      if (maxlot < 0)\n"
    "         maxlot = 0;\n"
    "\n"
    "      // C3: a per-trade risk budget, and a budget that respects what the day\n"
    "      // has already lost. Without this, A3 caps one trade at the whole daily\n"
    "      // limit -- a blast radius, not a budget.\n"
    "      if (_riscoPorTrade > 0) {\n"
    "         double patrimonio = AccountInfoDouble(ACCOUNT_EQUITY);\n"
    "         if (patrimonio > 0) {\n"
    "            double orcamentoTrade = patrimonio * _riscoPorTrade / 100.0;\n"
    "            double restante = riscoDia - MathMax(0.0, riscoConsumido());\n"
    "            double orcamento = MathMin(orcamentoTrade, restante);\n"
    "            if (orcamento <= 0) {\n"
    "               escreverLog(MSG_RISK_BUDGET_SPENT);\n"
    "               return 0;\n"
    "            }\n"
    "            double porRisco = MathFloor(orcamento / riscoPorContrato);\n"
    "            if (porRisco < maxlot)\n"
    "               maxlot = porRisco;\n"
    "         }\n"
    "      }\n"
    "\n"
    "      return (lot > maxlot) ? maxlot : lot;\n",
)

# ---------------------------------------------------------------- surfaces --
add(
    LT,
    "      bool spreadAceitavel();             // A4: entry spread guard\n",
    "      bool spreadAceitavel();             // A4: entry spread guard\n"
    "      double resultadoRealizado();        // C3: closed P&L this session\n"
    "      double riscoConsumido();            // C3: realised loss vs the daily cap\n",
)

add(
    LT,
    "// S1: SYMBOL_TRADE_TICK_SIZE returns 0 until the symbol is synchronised",
    "// C3: realised result since the last fecharDia(), from deal history. The\n"
    "// journal (B1) records the same events, but this reads the terminal's own\n"
    "// record so it stays correct if the EA was restarted mid-session.\n"
    "double LTrade::resultadoRealizado() {\n"
    "   datetime desde = _inicioDia;\n"
    "   if (desde <= 0)\n"
    "      return 0;\n"
    "   if (!HistorySelect(desde, TimeCurrent()))\n"
    "      return 0;\n"
    "   double total = 0;\n"
    "   int deals = HistoryDealsTotal();\n"
    "   for (int i = 0; i < deals; i++) {\n"
    "      ulong ticket = HistoryDealGetTicket(i);\n"
    "      if (ticket == 0)\n"
    "         continue;\n"
    "      if (HistoryDealGetString(ticket, DEAL_SYMBOL) != _Symbol)\n"
    "         continue;\n"
    "      if (_magic > 0 && (ulong)HistoryDealGetInteger(ticket, DEAL_MAGIC) != _magic)\n"
    "         continue;\n"
    "      if ((ENUM_DEAL_ENTRY)HistoryDealGetInteger(ticket, DEAL_ENTRY) != DEAL_ENTRY_OUT\n"
    "          && (ENUM_DEAL_ENTRY)HistoryDealGetInteger(ticket, DEAL_ENTRY) != DEAL_ENTRY_INOUT)\n"
    "         continue;\n"
    "      total += HistoryDealGetDouble(ticket, DEAL_PROFIT)\n"
    "             + HistoryDealGetDouble(ticket, DEAL_SWAP)\n"
    "             + HistoryDealGetDouble(ticket, DEAL_COMMISSION);\n"
    "   }\n"
    "   return total;\n"
    "}\n"
    "\n"
    "// C3: how much of the daily loss allowance is already gone. Negative results\n"
    "// (a profitable day) count as zero consumed.\n"
    "double LTrade::riscoConsumido() {\n"
    "   double resultado = resultadoRealizado() + precoPosicaoEmAberto();\n"
    "   return (resultado < 0) ? -resultado : 0;\n"
    "}\n"
    "\n"
    "// S1: SYMBOL_TRADE_TICK_SIZE returns 0 until the symbol is synchronised",
)

# ---------------------------------------------------------------- day start
add(
    LT,
    "      bool   _spreadAvisado;         // A4: log the refusal once per episode\n",
    "      bool   _spreadAvisado;         // A4: log the refusal once per episode\n"
    "      datetime _inicioDia;           // C3: start of the current session\n",
)
add(
    LT,
    "   _riscoPorTrade = 0;             // C3: off by default\n}",
    "   _riscoPorTrade = 0;             // C3: off by default\n"
    "   _inicioDia = 0;\n}",
)

# fecharDia marks the new session boundary.
add(
    LT,
    "void LTrade::fecharDia() {\n",
    "void LTrade::fecharDia() {\n"
    "   _inicioDia = TimeCurrent();   // C3: new session, budget resets\n",
)

# ---------------------------------------------------------------- wiring ---
for _ex in (EX, EX_T):
    add(_ex,
        "input double            ProgressivoAlvo = 100;                          // Progressive risk target (points)",
        "input double            ProgressivoAlvo = 100;                          // Progressive risk target (points)\n"
        "input double            RiscoPorTrade = 0;                              // Risk per trade, % of equity (0 = off)")
    add(_ex,
        "   _ladinoBot.setProgressivoAlvo(ProgressivoAlvo);   // S4",
        "   _ladinoBot.setProgressivoAlvo(ProgressivoAlvo);   // S4\n"
        "   _ladinoBot.setRiscoPorTrade(RiscoPorTrade);       // C3")

# ---------------------------------------------------------------- message --
add(MSG,
    'const string MSG_INVALID_RISK_INPUT = "Trade skipped: the stop distance or point value is zero, so position size cannot be computed";\n',
    'const string MSG_INVALID_RISK_INPUT = "Trade skipped: the stop distance or point value is zero, so position size cannot be computed";\n'
    'const string MSG_RISK_BUDGET_SPENT = "Trade skipped: the daily risk budget is exhausted";\n')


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

#!/usr/bin/env python3
"""A1 -- give the EA an identity on the book.

The EA sent orders with no magic number, so:

  * `aoNegociar()` booked EVERY deal on the symbol as its own, including
    manual trades and other EAs run on the same chart/symbol -- feeding the
    daily P&L, and therefore the A3 loss breaker, with foreign numbers;
  * `cancelarOrdemPendente()` cancelled EVERY pending order on the account,
    not just its own -- it could wipe a neighbouring strategy's working
    orders;
  * `alterarOrdem()` reused `PositionGetInteger(POSITION_MAGIC)` of whatever
    position happened to be selected, and could move the stop of a position
    the EA did not own.

This patch introduces a configurable magic number and uses it everywhere the
EA identifies its own work, plus an ownership check on the deal tape.

Reads only. Every edit asserts its anchor, encoding and line endings are
preserved, and `--dry-run` reports without touching disk.
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- anchors ---

LT = "Include/LadinoBot/Trade/LTrade.mqh"
EX = "Experts/LadinoBot.mq5"
EX_T = "Experts/LadinoBotTest.mq5"
MSG = "Include/LadinoBot/Languages/en.mqh"

EDITS = {}  # relpath -> list of (old, new)


def add(relpath, old, new):
    EDITS.setdefault(relpath, []).append((old, new))


# --- LTrade: a magic field, defaulted, with an accessor ---------------------
add(
    LT,
    "      bool   _perdaDiariaAtingida;   // A3: trips once, logs once\r\n",
    "      bool   _perdaDiariaAtingida;   // A3: trips once, logs once\r\n"
    "      ulong  _magic;                 // A1: identity on the book\r\n",
)
add(
    LT,
    "      bool limitePerdaDiariaAtingido();   // A3: daily-loss circuit breaker\r\n",
    "      bool limitePerdaDiariaAtingido();   // A3: daily-loss circuit breaker\r\n"
    "      void setMagic(ulong magic);         // A1\r\n"
    "      ulong getMagic();                   // A1\r\n",
)

# constructor default
add(
    LT,
    "   _perdaDiariaAtingida = false;   // A3\r\n}",
    "   _perdaDiariaAtingida = false;   // A3\r\n"
    "   _magic = 0;                     // A1: 0 == match nothing\r\n}",
)

# --- the accessors live with the other traded-parameter accessors ----------
add(
    LT,
    "ENUM_ATIVO LTrade::getTipoAtivo() {\r\n   return _tipoAtivo;\r\n}\r\n",
    "ENUM_ATIVO LTrade::getTipoAtivo() {\r\n   return _tipoAtivo;\r\n}\r\n"
    "\r\n"
    "// A1\r\n"
    "void LTrade::setMagic(ulong magic) {\r\n   _magic = magic;\r\n}\r\n"
    "\r\n"
    "ulong LTrade::getMagic() {\r\n   return _magic;\r\n}\r\n",
)

# --- stamp the magic on every order the EA creates -------------------------
# Each of these six sites builds a fresh _req after ZeroMemory(_req) and then
# sends it. Stamping next to the symbol keeps the assignment unambiguous.
for fn in ("comprarTP", "venderTP", "agendarCompra", "agendarVenda",
           "comprar", "vender"):
    pass  # handled by the symbol-line rewrite below

# The six creation sites all set `_req.symbol = _Symbol;` -- but so may
# others, so anchor on the unique surrounding lines instead.

# Anchor on the order TYPE line, which is unique per function, and stamp the
# magic on the line right after it.
# The (type, action) pair is unique per function; anchor on both lines so a
# bare ORDER_TYPE_SELL_LIMIT (which appears in both venderTP and agendarVenda)
# is never ambiguous.
# Anchor on the 4-line request preamble. `venderTP` and `agendarVenda` both
# open with SELL_LIMIT/PENDING/price, so the 4th line is what tells them apart.
add(
    LT,
    "   _req.type = ORDER_TYPE_BUY_LIMIT;\r\n   _req.action = TRADE_ACTION_PENDING;\r\n"
    "   _req.price = preco;\r\n   _req.symbol = _Symbol;\r\n",
    "   _req.type = ORDER_TYPE_BUY_LIMIT;\r\n   _req.magic = _magic;   // A1\r\n"
    "   _req.action = TRADE_ACTION_PENDING;\r\n"
    "   _req.price = preco;\r\n   _req.symbol = _Symbol;\r\n",
)
add(
    LT,
    "   _req.type = ORDER_TYPE_SELL_LIMIT;\r\n   _req.action = TRADE_ACTION_PENDING;\r\n"
    "   _req.price = preco;\r\n   _req.symbol = _Symbol;\r\n",
    "   _req.type = ORDER_TYPE_SELL_LIMIT;\r\n   _req.magic = _magic;   // A1\r\n"
    "   _req.action = TRADE_ACTION_PENDING;\r\n"
    "   _req.price = preco;\r\n   _req.symbol = _Symbol;\r\n",
)
add(
    LT,
    "   _req.type = ORDER_TYPE_SELL_LIMIT;\r\n   _req.action = TRADE_ACTION_PENDING;\r\n"
    "   _req.price = preco;\r\n   _req.stoplimit = preco;\r\n",
    "   _req.type = ORDER_TYPE_SELL_LIMIT;\r\n   _req.magic = _magic;   // A1\r\n"
    "   _req.action = TRADE_ACTION_PENDING;\r\n"
    "   _req.price = preco;\r\n   _req.stoplimit = preco;\r\n",
)
add(
    LT,
    "   _req.type = ORDER_TYPE_BUY_STOP_LIMIT;\r\n",
    "   _req.type = ORDER_TYPE_BUY_STOP_LIMIT;\r\n   _req.magic = _magic;   // A1\r\n",
)
# `comprar` sets the type without spaces; `vender` uses SELL + DEAL.
add(
    LT,
    "   _req.type=ORDER_TYPE_BUY;\r\n",
    "   _req.type=ORDER_TYPE_BUY;\r\n   _req.magic = _magic;   // A1\r\n",
)
add(
    LT,
    "   _req.type = ORDER_TYPE_SELL;\r\n   _req.action = TRADE_ACTION_DEAL;\r\n",
    "   _req.type = ORDER_TYPE_SELL;\r\n   _req.magic = _magic;   // A1\r\n"
    "   _req.action = TRADE_ACTION_DEAL;\r\n",
)

# --- cancel only our own pending orders ------------------------------------
add(
    LT,
    "void LTrade::cancelarOrdemPendente() {\r\n"
    "   ulong order_ticket; \r\n"
    "   for(int i = OrdersTotal() - 1; i>=0; i--) {\r\n"
    "      if((order_ticket = OrderGetTicket(i)) > 0) \r\n"
    "         cancelarOrdem(order_ticket);\r\n"
    "   } \r\n",
    "void LTrade::cancelarOrdemPendente() {\r\n"
    "   ulong order_ticket;\r\n"
    "   for(int i = OrdersTotal() - 1; i>=0; i--) {\r\n"
    "      if((order_ticket = OrderGetTicket(i)) <= 0)\r\n"
    "         continue;\r\n"
    "      // A1: only our own leftovers. This used to cancel every pending\r\n"
    "      // order on the account, wiping a neighbouring strategy's work.\r\n"
    "      if(!OrderSelect(order_ticket))\r\n"
    "         continue;\r\n"
    "      if(OrderGetString(ORDER_SYMBOL) != _Symbol)\r\n"
    "         continue;\r\n"
    "      if((ulong)OrderGetInteger(ORDER_MAGIC) != _magic)\r\n"
    "         continue;\r\n"
    "      cancelarOrdem(order_ticket);\r\n"
    "   }\r\n",
)
add(
    LT,
    "bool LTrade::cancelarOrdem(const ulong ticket) {\r\n"
    "   ZeroMemory(_req);\r\n"
    "   ZeroMemory(_res);\r\n"
    "   _req.action = TRADE_ACTION_REMOVE;\r\n"
    "   _req.magic = PositionGetInteger(POSITION_MAGIC);\r\n"
    "   _req.order = ticket;\r\n",
    "bool LTrade::cancelarOrdem(const ulong ticket) {\r\n"
    "   ZeroMemory(_req);\r\n"
    "   ZeroMemory(_res);\r\n"
    "   _req.action = TRADE_ACTION_REMOVE;\r\n"
    "   _req.magic = _magic;   // A1: was the magic of whatever position was selected\r\n"
    "   _req.order = ticket;\r\n",
)

# --- write-side: alterarOrdem must target our own position -----------------
add(
    LT,
    "bool LTrade::alterarOrdem(const string symbol, const double sl, const double tp) {\r\n"
    "\r\n"
    "   if (!PositionSelect(symbol))   \r\n"
    "      return false;\r\n",
    "bool LTrade::alterarOrdem(const string symbol, const double sl, const double tp) {\r\n"
    "\r\n"
    "   if (!PositionSelect(symbol))   \r\n"
    "      return false;\r\n"
    "   // A1: never move the stop of a position this EA does not own.\r\n"
    "   if(_magic > 0 && (ulong)PositionGetInteger(POSITION_MAGIC) != _magic) {\r\n"
    "      escreverLog(StringFormat(MSG_NOT_OWN_POSITION, IntegerToString(PositionGetInteger(POSITION_TICKET))));\r\n"
    "      return false;\r\n"
    "   }\r\n",
)
add(
    LT,
    "   _req.action = TRADE_ACTION_SLTP;\r\n"
    "   _req.symbol = symbol;\r\n"
    "   _req.magic = PositionGetInteger(POSITION_MAGIC);\r\n",
    "   _req.action = TRADE_ACTION_SLTP;\r\n"
    "   _req.symbol = symbol;\r\n"
    "   _req.magic = _magic;   // A1\r\n",
)

# --- read-side: ignore deals that are not ours -----------------------------
add(
    LT,
    "void LTrade::aoNegociar(const MqlTradeTransaction& trans, const MqlTradeRequest& request, const MqlTradeResult& result) {\r\n"
    "   if (trans.type == TRADE_TRANSACTION_DEAL_ADD) {\r\n",
    "void LTrade::aoNegociar(const MqlTradeTransaction& trans, const MqlTradeRequest& request, const MqlTradeResult& result) {\r\n"
    "   if (trans.type == TRADE_TRANSACTION_DEAL_ADD) {\r\n"
    "      // A1: this used to book every deal on the symbol, including manual\r\n"
    "      // trades and other EAs -- corrupting the daily P&L and, through it,\r\n"
    "      // the A3 loss breaker. Ignore anything that is not ours.\r\n"
    "      if(!HistoryDealSelect(trans.deal))\r\n"
    "         return;\r\n"
    "      if(HistoryDealGetString(trans.deal, DEAL_SYMBOL) != _Symbol)\r\n"
    "         return;\r\n"
    "      if(_magic > 0 && (ulong)HistoryDealGetInteger(trans.deal, DEAL_MAGIC) != _magic)\r\n"
    "         return;\r\n",
)

# --- finalizarPosicao: stamp the closing request too -----------------------
add(
    LT,
    "      _stop.price = preco;\r\n",
    "      _stop.price = preco;\r\n      _stop.magic = _magic;   // A1\r\n",
)

# --- expert: expose the input and wire it ---------------------------------
for _ex in (EX, EX_T):
    add(
        _ex,
        "input int               PerdaMaxima = -30;                              // Daily Max Loss",
        "input int               PerdaMaxima = -30;                              // Daily Max Loss\n"
        "input long              MagicNumber = 20260101;                         // Magic Number (unique per chart)",
    )
    add(
        _ex,
        "   _ladinoBot.setPerdaMaxima(PerdaMaxima);",
        "   _ladinoBot.setPerdaMaxima(PerdaMaxima);\n"
        "   _ladinoBot.setMagic((ulong)MagicNumber);   // A1",
    )

# --- a message for the ownership refusal ----------------------------------
add(
    MSG,
    'const string MSG_DAILY_LOSS_LIMIT_STOP = "Daily loss limit reached (%s of %s): no new entries today";\r\n',
    'const string MSG_DAILY_LOSS_LIMIT_STOP = "Daily loss limit reached (%s of %s): no new entries today";\r\n'
    'const string MSG_NOT_OWN_POSITION = "Ignoring position %s: it does not carry this EA\'s magic number";\r\n',
)


# ------------------------------------------------------------------ engine ---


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

    failures = []
    plan = []
    for rel, edits in EDITS.items():
        path = ROOT / rel
        raw = path.read_bytes()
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
        text = flat.replace("\n", "\r\n") if crlf else flat
        plan.append((rel, enc, crlf, raw, text))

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
        if crlf and "\n" in text.replace("\r\n", ""):
            print(f"ABORTED -- {rel}: line endings would drift")
            return 1
        out = text.encode(enc)
        if enc == "utf-16" and out[:2] != raw[:2]:
            print(f"ABORTED -- {rel}: BOM would change")
            return 1
        (ROOT / rel).write_bytes(out)

    print(f"applied {total} edits across {len(EDITS)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())

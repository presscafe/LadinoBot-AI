#!/usr/bin/env python3
"""B1 -- trade journal to CSV.

For a Brazilian day trader this is not a performance vanity metric, it is the
raw material for the monthly DARF filing: day-trade gains are taxed at 20%,
declared via DARF 6015 by the last business day of the following month, with
roughly 0.33%/day interest on late payment and no annual exemption for day
trading or futures (docs/MARKET-2026.md §4).

One row per **realisation**, which is what a partial close produces -- so a
position scaled out over three objectives yields three taxable rows, not one.

Columns are dictated by the tax use case:
  date, symbol, magic, direction, contracts, entry, exit, points,
  gross, costs, net, result

Hooked into fecharPosicionamento(), which is the only place a realised result
is computed, at both of its branches.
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


# --- declaration -----------------------------------------------------------
add(
    LT,
    "      bool spreadAceitavel();             // A4: entry spread guard\n",
    "      bool spreadAceitavel();             // A4: entry spread guard\n"
    "      void registrarTrade(double entrada, double saida, double contratos,\n"
    "                          double pontos, double bruto, double custos);   // B1\n",
)

# --- implementation --------------------------------------------------------
# Appended after the A3 breaker implementation, keeping the new block together.
add(
    LT,
    "double LTrade::validarFinanceiro(double lot, double sl) {\n"
    "   if (!spreadAceitavel())\n",
    "// B1: append one row per realisation. Called from fecharPosicionamento() at\n"
    "// both of its branches, so a position scaled out over several objectives\n"
    "// produces one row per close rather than one row per position -- which is\n"
    "// what a monthly DARF reconciliation needs.\n"
    "void LTrade::registrarTrade(double entrada, double saida, double contratos,\n"
    "                            double pontos, double bruto, double custos) {\n"
    "   string arquivo = StringFormat(\"LadinoBot_%s_%I64u.csv\", _Symbol, _magic);\n"
    "   int handle = FileOpen(arquivo, FILE_READ|FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ, ';');\n"
    "   if(handle == INVALID_HANDLE) {\n"
    "      escreverLog(StringFormat(MSG_JOURNAL_FAIL, arquivo, GetLastError()));\n"
    "      return;\n"
    "   }\n"
    "   FileSeek(handle, 0, SEEK_END);\n"
    "   if(FileTell(handle) == 0)\n"
    "      FileWrite(handle, \"data;simbolo;magic;direcao;contratos;entrada;saida;pontos;bruto;custos;liquido;resultado\");\n"
    "   FileWrite(handle,\n"
    "      TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS),\n"
    "      _Symbol,\n"
    "      IntegerToString(_magic),\n"
    "      (_posicaoAtual == COMPRADO) ? \"BUY\" : \"SELL\",\n"
    "      DoubleToString(MathAbs(contratos), 0),\n"
    "      DoubleToString(entrada, _Digits),\n"
    "      DoubleToString(saida, _Digits),\n"
    "      DoubleToString(pontos, 0),\n"
    "      DoubleToString(bruto, 2),\n"
    "      DoubleToString(-custos, 2),\n"
    "      DoubleToString(bruto - custos, 2),\n"
    "      (bruto - custos >= 0) ? \"GANHO\" : \"PERDA\");\n"
    "   FileClose(handle);\n"
    "}\n"
    "\n"
    "double LTrade::validarFinanceiro(double lot, double sl) {\n"
    "   if (!spreadAceitavel())\n",
)

# --- hook 1: full close ----------------------------------------------------
add(
    LT,
    "         double realizado = pontos * _valorPonto * MathAbs(_posicoes[0].volumeAtual);\n"
    "         _financeiro += realizado;\n"
    "   \n"
    "         double cc = (_tipoAtivo == ATIVO_INDICE) ? _valorCorretagem * MathAbs(_posicoes[0].volumeAtual) : _valorCorretagem;\n"
    "         _posicoes[0].corretagem += cc;\n"
    "         _corretagem += cc;\n"
    "         _financeiroAtual += realizado - cc;\n",
    "         double realizado = pontos * _valorPonto * MathAbs(_posicoes[0].volumeAtual);\n"
    "         _financeiro += realizado;\n"
    "   \n"
    "         double cc = (_tipoAtivo == ATIVO_INDICE) ? _valorCorretagem * MathAbs(_posicoes[0].volumeAtual) : _valorCorretagem;\n"
    "         _posicoes[0].corretagem += cc;\n"
    "         _corretagem += cc;\n"
    "         _financeiroAtual += realizado - cc;\n"
    "         registrarTrade(_posicoes[0].precoEntrada, preco, _posicoes[0].volumeAtual,\n"
    "                        pontos, realizado, cc);   // B1\n",
)

# --- hook 2: partial close -------------------------------------------------
add(
    LT,
    "         double realizado = pontos * _valorPonto * MathAbs(v);\n"
    "         _financeiro += realizado;\n"
    "         \n"
    "         double cc = (_tipoAtivo == ATIVO_INDICE) ? _valorCorretagem * MathAbs(v) : _valorCorretagem;\n"
    "         _posicoes[0].corretagem += cc;\n"
    "         _corretagem += cc;\n"
    "         _financeiroAtual += realizado - cc;\n",
    "         double realizado = pontos * _valorPonto * MathAbs(v);\n"
    "         _financeiro += realizado;\n"
    "         \n"
    "         double cc = (_tipoAtivo == ATIVO_INDICE) ? _valorCorretagem * MathAbs(v) : _valorCorretagem;\n"
    "         _posicoes[0].corretagem += cc;\n"
    "         _corretagem += cc;\n"
    "         _financeiroAtual += realizado - cc;\n"
    "         registrarTrade(_posicoes[0].precoEntrada, preco, v, pontos, realizado, cc);   // B1\n",
)

# --- messages --------------------------------------------------------------
add(
    MSG,
    'const string MSG_SPREAD_TOO_WIDE = "Entry skipped: spread %d points exceeds the %d point limit";\n',
    'const string MSG_SPREAD_TOO_WIDE = "Entry skipped: spread %d points exceeds the %d point limit";\n'
    'const string MSG_JOURNAL_FAIL = "Trade journal %s could not be opened (error %d): this trade is missing from the CSV";\n',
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

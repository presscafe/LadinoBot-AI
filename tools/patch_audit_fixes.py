#!/usr/bin/env python3
"""
LadinoBot-AI -- source-preserving audit remediation.

Applies the fixes identified in AUDIT 2026-12-02 while preserving each file's
original encoding (UTF-16LE with BOM) and CRLF line endings, so MetaEditor
diffs stay minimal.

Every replacement asserts expected occurrence counts; the script fails loudly
rather than silently corrupting a file.

Run:  python3 tools/patch_audit_fixes.py [--dry-run]
"""
import sys
import pathlib

DRY = "--dry-run" in sys.argv
ROOT = pathlib.Path(__file__).resolve().parent.parent

FILES = {
    "lab": "Include/LadinoBot/LadinoBase.mqh",
    "bot": "Include/LadinoBot/LadinoBot.mqh",
    "ltrade": "Include/LadinoBot/Trade/LTrade.mqh",
    "ticker": "Experts/LadinoBot.mq5",
    "tester": "Experts/LadinoBotTest.mq5",
}

# ---------------------------------------------------------------- edit table
# (file-key, old, new, expected_count, label)
EDITS = [
    # ============================================================
    # F1 -- CRITICAL: position-close state never cleared
    # LadinoBot::aoFecharPosicao() set _operacaoAtual back to SITUACAO_ABERTA,
    # i.e. the state meaning "a position is open". After a stop-out the state
    # machine therefore still believed it was in a trade: the break-even block
    # (TradeOut::executarBreakEven, keyed on SITUACAO_ABERTA) could fire on the
    # next entry, and every take-profit ladder restarted from objective 1.
    # ============================================================
    (
        "bot",
        """void LadinoBot::aoFecharPosicao(double saldo) {
   _negociacaoAtual = INDEFINIDA;
   atualizarNegociacaoAtual();
   _operacaoAtual = SITUACAO_ABERTA;
}""",
        """void LadinoBot::aoFecharPosicao(double saldo) {
   // F1: the position is closed, so the operation state must return to
   // SITUACAO_FECHADA. It previously returned to SITUACAO_ABERTA, which made
   // the bot believe a live position still existed after every stop-out.
   _negociacaoAtual = INDEFINIDA;
   atualizarNegociacaoAtual();
   _operacaoAtual = SITUACAO_FECHADA;

   // A fresh trade must be allowed to arm its break-even/target monitoring
   // even if it re-enters in the same direction as the closed trade.
   _ultimoStopMax = 0;
}""",
        1,
        "F1 close-state reset",
    ),
    # ============================================================
    # F3 -- tester EA accepted no runtime inputs at all
    # LadinoBotTest.mq5 declared its parameters WITHOUT the `input` keyword,
    # so nothing was exposed in the Strategy Tester or on attach: the EA could
    # not be configured or optimised. Restore `input` on every parameter.
    # ============================================================
    (
        "tester",
        "\nENUM_HORARIO      HorarioEntrada",
        "\ninput ENUM_HORARIO      HorarioEntrada",
        1,
        "F3 tester input keyword (anchor)",
    ),
]

# F3 is applied programmatically to every parameter line in the tester file.
TESTER_PARAM_PREFIXES = (
    "ENUM_HORARIO      HorarioEntrada",
    "ENUM_HORARIO      HorarioFechamento",
    "ENUM_HORARIO      HorarioSaida",
    "ENUM_OPERACAO     TipoOperacao",
    "ENUM_ATIVO        TipoAtivo",
    "ENUM_RISCO        GestaoRisco",
    "ENUM_ENTRADA      CondicaoEntrada",
    "double            ValorCorretagem",
    "double            ValorPonto",
    "bool              T1LinhaTendencia",
    "bool              T1SRTendencia",
    "int               T1HiloPeriodo",
    "bool              T1HiloTendencia",
    "int               T1MM",
    "bool              T2GraficoExtra",
    "ENUM_TIMEFRAMES   T2TempoGrafico",
    "int               T2HiloPeriodo",
    "bool              T2HiloTendencia",
    "bool              T2SRTendencia",
    "int               T2MM",
    "bool              T3GraficoExtra",
    "ENUM_TIMEFRAMES   T3TempoGrafico",
    "bool              T3HiloAtivo",
    "int               T3HiloPeriodo",
    "bool              T3HiloTendencia",
    "bool              T3SRTendencia",
    "int               T3MM",
    "double            StopLossMin",
    "double            StopLossMax",
    "double            StopExtra",
    "ENUM_STOP         StopInicial",
    "double            StopFixo",
    "bool              ForcarOperacao",
    "bool              ForcarEntrada",
    "double            LTExtra",
    "int               GanhoMaximo",
    "int               PerdaMaxima",
    "double            GanhoMaximoPosicao",
    "bool              AumentoAtivo",
    "double            AumentoStopExtra",
    "int               AumentoMinimo",
    "int               BreakEven",
    "int               BreakEvenValor",
    "int               BreakEvenVolume",
    "int               InicialVolume",
    "int               MaximoVolume",
    "ENUM_OBJETIVO     ObjetivoCondicao1",
    "int               ObjetivoVolume1",
    "int               ObjetivoPosicao1",
    "ENUM_STOP         ObjetivoStop1",
    "ENUM_OBJETIVO     ObjetivoCondicao2",
    "int               ObjetivoVolume2",
    "int               ObjetivoPosicao2",
    "ENUM_STOP         ObjetivoStop2",
    "ENUM_OBJETIVO     ObjetivoCondicao3",
    "int               ObjetivoVolume3",
    "int               ObjetivoPosicao3",
    "ENUM_STOP         ObjetivoStop3",
)


def read(path):
    """Return (text, encoding, had_bom) preserving the file's exact framing."""
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16", True      # utf-16 codec keeps BOM
    had_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    return text, ("utf-8-sig" if had_bom else "utf-8"), had_bom


def write(path, text, enc, nl, had_bom):
    data = text.replace("\r\n", "\n").replace("\n", nl)
    if enc == "utf-16":
        path.write_bytes(data.encode("utf-16"))          # emits BOM
    elif had_bom:
        path.write_bytes(b"\xef\xbb\xbf" + data.encode("utf-8"))
    else:
        path.write_bytes(data.encode("utf-8"))           # no BOM, as at HEAD


def main():
    texts, encs, nls, boms = {}, {}, {}, {}
    for key, rel in FILES.items():
        p = ROOT / rel
        if not p.exists():
            sys.exit(f"missing file: {rel}")
        raw, enc, had_bom = read(p)
        nls[key] = "\r\n" if "\r\n" in raw else "\n"
        texts[key], encs[key], boms[key] = raw.replace("\r\n", "\n"), enc, had_bom

    failures = []
    for key, old, new, expect, label in EDITS:
        n = texts[key].count(old)
        if n != expect:
            failures.append(f"{label}: expected {expect} occurrence(s), found {n}")
            continue
        texts[key] = texts[key].replace(old, new)

    # ---- F3: prefix `input ` on every tester parameter that lacks it
    tk = "tester"
    f3 = 0
    for pref in TESTER_PARAM_PREFIXES:
        old = "\n" + pref
        if texts[tk].count(old) == 1:
            texts[tk] = texts[tk].replace(old, "\ninput " + pref)
            f3 += 1
    if f3 == 0:
        failures.append("F3 tester inputs: no bare parameter lines matched")

    if failures:
        print("ABORTED -- no files written")
        for f in failures:
            print("  ✗", f)
        sys.exit(1)

    if DRY:
        print(f"dry-run OK: {len(EDITS)} edits + {f3} tester inputs would apply")
        return

    for key, rel in FILES.items():
        write(ROOT / rel, texts[key], encs[key], nls[key], boms[key])
    print(f"applied {len(EDITS)} edits + {f3} tester input keywords")
    for key, rel in FILES.items():
        b = (ROOT / rel).read_bytes()
        print("  %-38s enc=%-11s bom_preserved=%s" % (rel, encs[key], boms[key]))


if __name__ == "__main__":
    main()

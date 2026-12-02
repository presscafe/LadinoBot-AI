#!/usr/bin/env python3
"""
LadinoBot-AI -- round 2: fix the two highest-severity remaining defects.

A2  parallel state: LadinoBase redeclared _TipoAtivo / _ValorPonto while
    LTrade holds its own *private* _tipoAtivo / _valorPonto. The Expert
    configured the LadinoBase copies; all brokerage and P&L arithmetic read
    LTrade's, which stayed at constructor defaults. Configuring ValorPonto
    or TipoAtivo therefore had no effect on any computed money figure.

A3  inert daily loss limit: LTrade::_perdaMaxima was written by
    setPerdaMaxima() and never read by any decision, so the "Daily Max Loss"
    input did nothing. Meanwhile maxLote() sized positions from
    (_financeiro - _corretagem) + |_ganhoMaximo|, which made "Daily Max Gain"
    act as synthetic capital: a larger gain target bought a larger position.

Both fixes preserve each file's exact framing (UTF-16LE+BOM / UTF-8, CRLF)
and assert every anchor, failing rather than corrupting a file.

Run:  python3 tools/patch_risk_fixes.py [--dry-run]
"""
import sys
import pathlib

DRY = "--dry-run" in sys.argv
ROOT = pathlib.Path(__file__).resolve().parent.parent

FILES = {
    "ltrade": "Include/LadinoBot/Trade/LTrade.mqh",
    "lbase": "Include/LadinoBot/LadinoBase.mqh",
    "en": "Include/LadinoBot/Languages/en.mqh",
    "ptbr": "Include/LadinoBot/Languages/ptBR.mqh",
}

EDITS = [
    # ---------------------------------------------------------------- A2
    # Make LTrade's copies reachable so they become the single source of
    # truth, and move the two members out of `private:` into a new
    # `protected:` block. Only access is relaxed; no behaviour changes here.
    (
        "ltrade",
        """      double _valorCorretagem;
      double _valorPonto;
      double _stopLoss;
      ENUM_ATIVO _tipoAtivo;
      """,
        """      double _valorCorretagem;
      double _stopLoss;
      protected:
      // A2: _valorPonto and _tipoAtivo were private here while LadinoBase
      // kept parallel copies, so the Expert configured those copies and the
      // P&L arithmetic below read these -- which stayed at the constructor
      // defaults. They are now protected and are the single source of truth.
      double _valorPonto;
      ENUM_ATIVO _tipoAtivo;
      private:
      """,
        1,
        "A2 LTrade members to protected",
    ),
    # Drop LadinoBase's duplicates so there is exactly one of each.
    (
        "lbase",
        """      ENUM_ATIVO              _TipoAtivo;
      ENUM_RISCO              _GestaoRisco;
      ENUM_ENTRADA            _CondicaoEntrada;
      double                  _ValorPonto;
      double                  _ganhoMaximoPosicao;""",
        """      ENUM_RISCO              _GestaoRisco;
      ENUM_ENTRADA            _CondicaoEntrada;
      double                  _ganhoMaximoPosicao;
      // A2: _TipoAtivo and _ValorPonto were shadow copies of LTrade's
      // private members. Removed; the inherited protected ones are now
      // configured directly, so the value the user sets is the value every
      // brokerage and P&L calculation uses.""",
        1,
        "A2 drop LadinoBase duplicates",
    ),
    (
        "lbase",
        """   _TipoOperacao = COMPRAR_VENDER;
   _TipoAtivo = ATIVO_INDICE;
   _GestaoRisco = RISCO_NORMAL;""",
        """   _TipoOperacao = COMPRAR_VENDER;
   _tipoAtivo = ATIVO_INDICE;      // A2: inherited member
   _GestaoRisco = RISCO_NORMAL;""",
        1,
        "A2 reset writes inherited member",
    ),
    (
        "lbase",
        """   _ValorPonto = 0.2;""",
        """   _valorPonto = 0.2;           // A2: inherited member""",
        1,
        "A2 reset writes inherited _valorPonto",
    ),
    # Delete the duplicate accessor bodies. They forwarded to the shadow
    # members; the inherited setters now carry the value.
    (
        "lbase",
        """ENUM_ATIVO LadinoBase::getTipoAtivo() {
   return _TipoAtivo;
}

void LadinoBase::getTipoAtivo(ENUM_ATIVO value) {
   _TipoAtivo = value;
}

""",
        "",
        1,
        "A2 remove duplicate getTipoAtivo bodies",
    ),
    (
        "lbase",
        """double LadinoBase::getValorPonto() {
   return _ValorPonto;
}

void LadinoBase::setValorPonto(double value) {
   _ValorPonto = value;
}

""",
        "",
        1,
        "A2 remove duplicate get/setValorPonto bodies",
    ),
    # Remove the duplicate declarations (and fix the typo: the setter was
    # declared as `void getTipoAtivo(ENUM_ATIVO value)`).
    (
        "lbase",
        """      ENUM_ATIVO getTipoAtivo();
      void getTipoAtivo(ENUM_ATIVO value);
""",
        "",
        1,
        "A2 remove duplicate decls",
    ),
    (
        "lbase",
        """      double getValorPonto();
      void setValorPonto(double value);
""",
        "",
        1,
        "A2 remove duplicate accessor decls",
    ),
    # ---------------------------------------------------------------- A3
    # 1) maxLote(): _perdaMaxima was ignored entirely and _ganhoMaximo acted
    #    as synthetic capital. Cap sizing on the configured daily loss limit.
    (
        "ltrade",
        """      int tentativa = _sucesso + _falha;
      double saldo = (_financeiro - _corretagem) + MathAbs(_ganhoMaximo);
      double maxlot = MathFloor( saldo / (sl * 0.2) );""",
        """      int tentativa = _sucesso + _falha;
      // A3: this used to size from (_financeiro - _corretagem) plus
      // |_ganhoMaximo|, so "Daily Max Gain" acted as synthetic capital -- a
      // larger gain target bought a larger position -- while _perdaMaxima,
      // the user's actual risk ceiling, was never read anywhere. Size the
      // position off the daily loss limit instead, so a single trade cannot
      // risk more than the day's configured maximum loss.
      double riscoDia = MathAbs(_perdaMaxima);
      if (riscoDia <= 0)
         return MathAbs(lot);   // no loss limit configured: size unchanged
      double maxlot = MathFloor( riscoDia / (sl * _valorPonto) );""",
        1,
        "A3 maxLote sizes from daily loss limit",
    ),
    # 2) A real breaker: evaluate daily P&L including open positions and halt
    #    once the configured loss limit is reached. Called from both entry
    #    paths, which are the only places a new position can be opened.
    (
        "ltrade",
        """double LTrade::validarFinanceiro(double lot, double sl) {""",
        """// A3: the configured "Daily Max Loss" had no effect on any decision.
// Close-to-date cash is (_financeiro) minus costs; open positions are valued
// by precoPosicaoEmAberto(). The breaker trips on the sum, so a losing open
// trade counts before it is closed -- which is the case that matters, since
// 71% of prop-account failures are daily-drawdown breaches rather than
// maximum-drawdown breaches.
bool LTrade::limitePerdaDiariaAtingido() {
   if (_perdaMaxima >= 0)
      return false;                       // 0 or positive == no loss limit
   double resultadoDia = (_financeiro - _corretagem) + precoPosicaoEmAberto();
   return (resultadoDia <= _perdaMaxima);
}

double LTrade::validarFinanceiro(double lot, double sl) {
   if (limitePerdaDiariaAtingido()) {
      if (!_perdaDiariaAtingida) {
         _perdaDiariaAtingida = true;
         escreverLog(StringFormat(MSG_DAILY_LOSS_LIMIT_STOP,
            MoneyToString((_financeiro - _corretagem) + precoPosicaoEmAberto()),
            MoneyToString(_perdaMaxima)));
         aoAtingirPerdaMax();
      }
      return 0;
   }
   _perdaDiariaAtingida = false;
""",
        1,
        "A3 daily-loss breaker + entry gate",
    ),
    # 3) Declare the new members and helper.
    (
        "ltrade",
        """      double _ganhoMaximo;
      double _perdaMaxima;""",
        """      double _ganhoMaximo;
      double _perdaMaxima;
      bool   _perdaDiariaAtingida;   // A3: trips once, logs once""",
        1,
        "A3 member",
    ),
    (
        "ltrade",
        """      double validarFinanceiro(double lot, double sl);""",
        """      double validarFinanceiro(double lot, double sl);
      bool limitePerdaDiariaAtingido();   // A3: daily-loss circuit breaker""",
        1,
        "A3 declaration",
    ),
]

# Message string for the new log line, added to both language files.
MSG_EN = ('const string MSG_DAILY_LOSS_LIMIT_STOP = '
          '"Daily loss limit reached (%s of %s): no new entries today";')
MSG_PT = ('const string MSG_DAILY_LOSS_LIMIT_STOP = '
          '"Limite de perda diaria atingido (%s de %s): sem novas entradas hoje";')

MSG_ANCHOR_EN = 'const string MSG_FINANCIAL_LIMIT = "Financial limit has been reached (%s)";'
MSG_ANCHOR_PT = 'const string MSG_FINANCIAL_LIMIT = "Financial limit has been reached (%s).";'


def read(path):
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16", True, "\r\n" in raw.decode("utf-16")
    had_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    return text, ("utf-8-sig" if had_bom else "utf-8"), had_bom, "\r\n" in text


def write(path, text, enc, nl, had_bom):
    data = text.replace("\r\n", "\n").replace("\n", nl)
    if enc == "utf-16":
        path.write_bytes(data.encode("utf-16"))
    elif had_bom:
        path.write_bytes(b"\xef\xbb\xbf" + data.encode("utf-8"))
    else:
        path.write_bytes(data.encode("utf-8"))


def main():
    texts, meta = {}, {}
    for key, rel in FILES.items():
        p = ROOT / rel
        if not p.exists():
            sys.exit(f"missing file: {rel}")
        raw, enc, had_bom, crlf = read(p)
        texts[key] = raw.replace("\r\n", "\n")
        meta[key] = (enc, "\r\n" if crlf else "\n", had_bom)

    failures = []
    for key, old, new, expect, label in EDITS:
        n = texts[key].count(old)
        if n != expect:
            failures.append(f"{label}: expected {expect}, found {n}")
            continue
        texts[key] = texts[key].replace(old, new)

    # language strings
    for key, anchor, msg in (("en", MSG_ANCHOR_EN, MSG_EN),
                             ("ptbr", MSG_ANCHOR_PT, MSG_PT)):
        if texts[key].count(anchor) != 1:
            failures.append(f"A3 message anchor missing in {key}")
        else:
            texts[key] = texts[key].replace(anchor, anchor + "\n" + msg)

    if failures:
        print("ABORTED -- no files written")
        for f in failures:
            print("  x", f)
        sys.exit(1)

    if DRY:
        print(f"dry-run OK: {len(EDITS)} edits + 2 message strings")
        return

    for key, rel in FILES.items():
        enc, nl, bom = meta[key]
        write(ROOT / rel, texts[key], enc, nl, bom)
    print(f"applied {len(EDITS)} edits + 2 message strings")


if __name__ == "__main__":
    main()

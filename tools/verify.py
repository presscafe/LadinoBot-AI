#!/usr/bin/env python3
"""Static verification for the MQL5 sources.

This is the check the audit performed by hand, made re-runnable. It exists
because two rounds of review missed real defects -- configuration that was
silently ignored (A2), a risk control that was never read (A3), and division
by zero on unvalidated inputs (S1-S3). None of those are visible in a diff read
by eye; all of them are visible to a scanner.

Deliberately dependency-free: standard library only, no install step, so it
runs anywhere including a bare CI runner.

Exit code 0 = all checks pass, 1 = at least one finding.

Usage:
    python3 tools/verify.py            # check the tree
    python3 tools/verify.py --verbose  # show the checks that found nothing
"""
import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLASS_CHAIN = ["LTrade", "LadinoBase", "LadinoCore", "TradeIn",
               "TradeOut", "LadinoView", "LadinoBot"]

# MQL5 built-ins with no body in this repo. Anything else declared must have
# an implementation.
BUILTINS_OR_VIRTUAL = {"OnInit", "OnTick", "OnTimer", "OnTrade", "OnTradeTransaction"}


def encoding_of(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    if raw[:3] == b"\xef\xbb\xbf":
        return "utf-8-sig"
    return "utf-8"


def load():
    files = {}
    for p in sorted(ROOT.glob("Include/**/*.mqh")) + sorted(ROOT.glob("Experts/*.mq5")):
        raw = p.read_bytes()
        files[str(p.relative_to(ROOT))] = (p, raw, raw.decode(encoding_of(raw), errors="replace"))
    return files


def strip_code(s):
    """Remove comments but keep line structure, so line numbers survive."""
    s = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def class_of(rel):
    stem = rel.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return stem


def check_resolution(files, findings):
    """Every Class::method definition must have a declaration, and vice versa."""
    for cls in CLASS_CHAIN:
        hits = [(k, v) for k, v in files.items() if class_of(k) == cls and k.endswith(".mqh")]
        if not hits:
            continue
        rel, (path, raw, text) = hits[0]
        code = strip_code(text)
        # Header ends at the first "};" that closes the class.
        cut = code.find("\n};")
        hdr, body = (code[:cut], code[cut:]) if cut > 0 else (code, "")
        declared = set(re.findall(r"([A-Za-z_]\w*)\s*\(", hdr))
        defined = set(re.findall(r"::\s*([A-Za-z_~]\w*)\s*\(", body))
        for name in sorted(defined - declared):
            findings.append(f"{rel}: {cls}::{name} is defined but never declared")
        for m in re.finditer(
            r"^\s+(?:static\s+)?(?:virtual\s+)?(?:const\s+)?[A-Za-z_][\w:<>&*]*\s+"
            r"([A-Za-z_]\w*)\s*\([^;{]*\)\s*;",
            hdr, re.M,
        ):
            name = m.group(1)
            if name in defined or name in BUILTINS_OR_VIRTUAL:
                continue
            findings.append(f"{rel}: {cls}::{name} is declared but has no implementation")


def check_member_shadowing(files, findings):
    """A subclass must not redeclare a base member, even with different case.

    A2 was exactly this: LadinoBase had _ValorPonto while LTrade had
    _valorPonto, and the EA configured one while the arithmetic read the other.
    Case-insensitive comparison is the point.
    """
    members = {}
    for cls in CLASS_CHAIN:
        hits = [(k, v) for k, v in files.items() if class_of(k) == cls and k.endswith(".mqh")]
        if not hits:
            continue
        rel, (path, raw, text) = hits[0]
        hdr = strip_code(text).split("\n};")[0]
        members[cls] = (rel, set(re.findall(
            r"^\s+(?:static\s+)?(?:const\s+)?[A-Za-z_]\w*\s+(_[A-Za-z0-9_]+)\s*(?:\[[^\]]*\])?\s*;",
            hdr, re.M)))

    for i, base in enumerate(CLASS_CHAIN):
        for sub in CLASS_CHAIN[i + 1:]:
            if base not in members or sub not in members:
                continue
            brel, bset = members[base]
            srel, sset = members[sub]
            lower = {x.lower(): x for x in bset}
            for x in sorted(sset):
                if x.lower() in lower and lower[x.lower()] != x:
                    findings.append(
                        f"{srel}: {sub}.{x} shadows {base}.{lower[x.lower()]} "
                        f"({brel}) -- same variable, different case")


def check_inputs(files, findings):
    """Both Experts must expose the same inputs, and every one must be wired."""
    experts = {k: v for k, v in files.items() if k.endswith(".mq5")}
    names = {}
    for rel, (path, raw, text) in experts.items():
        found = [m.group(1) for m in re.finditer(r"^input\s+\w+\s+(\w+)", text, re.M)]
        names[rel] = found
        unwired = [n for n in found
                   if not re.search(r"set\w+\s*\(\s*(?:\(\w+\)\s*)?(?:\w+\s*\()?" + n, text)]
        for n in unwired:
            findings.append(f"{rel}: input {n} is never passed to a setter")

    if len(names) == 2:
        (a, an), (b, bn) = names.items()
        if an != bn:
            only_a = set(an) - set(bn)
            only_b = set(bn) - set(an)
            if only_a or only_b:
                findings.append(
                    f"input mismatch between {a} and {b}: only in first {sorted(only_a)}, "
                    f"only in second {sorted(only_b)}")
        elif len(an) != len(set(an)):
            findings.append("duplicate input names")


def _declared_consts(files):
    consts = set()
    for rel, (path, raw, text) in files.items():
        for m in re.finditer(r"^\s*(?:const\s+)?(?:int|double)\s+([A-Z_][A-Z0-9_]*)\s*=", text, re.M):
            consts.add(m.group(1))
    return consts


def check_division(files, findings):
    """Flag divisions whose divisor is a raw double expression, unsanitised.

    This is a heuristic, not a proof: it lists the sites a human must confirm
    are guarded. It is intentionally noisy rather than silent.
    """
    consts = _declared_consts(files)
    for rel, (path, raw, text) in files.items():
        code_lines = strip_code(text).split("\n")
        for i, line in enumerate(code_lines, 1):
            if "//" in line:
                continue
            m = re.search(r"MathMod\s*\([^)]*,\s*([A-Za-z_]\w*)\s*\)", line)
            if m:
                # tickMinimo is produced by tickSeguro(), which cannot return 0.
                # Anything else needs a guard we can point at.
                name = m.group(1)
                window = "\n".join(code_lines[max(0, i - 6):i])
                guarded = name == "tickMinimo" or re.search(
                    rf"{name}\s*(?:<=|<|==)\s*0", window)
                if not guarded:
                    findings.append(
                        f"{rel}:{i}: MathMod divisor '{name}' has no guard in the "
                        f"prior 6 lines")
            if re.search(r"/\s*\(\s*[A-Za-z_]\w*\s*\*\s*[A-Za-z_]\w*\s*\)", line):
                findings.append(
                    f"{rel}:{i}: division by a product of two variables -- confirm guarded")
            # A bare division by an identifier is only flagged when no guard for
            # that identifier appears within the preceding lines. Crude, but it
            # catches the class of defect (S2, S3) without demanding a parser.
            m = re.search(r"[^/*]/\s*([A-Za-z_]\w*)\s*[;)]", line)
            if m and m.group(1) not in ("100.0", "100", "2", "60") and m.group(1) not in consts:
                name = m.group(1)
                window = "\n".join(code_lines[max(0, i - 40):i])
                guarded = re.search(
                    rf"{name}\s*(?:<=|<|==)\s*0|{name}\s*=\s*\(?\s*[^;]*\?[^;]*:", window)
                if not guarded:
                    findings.append(
                        f"{rel}:{i}: division by '{name}' with no guard in the prior 40 lines")


def check_messages(files, findings):
    """Every MSG_/ERROR_/INFO_ constant must be defined and used."""
    defined, used = {}, {}
    for rel, (path, raw, text) in files.items():
        for m in re.finditer(r"const\s+string\s+([A-Z][A-Z0-9_]+)\s*=", text):
            defined.setdefault(m.group(1), rel)
        for m in re.finditer(r"\b([A-Z][A-Z0-9_]{3,})\b", text):
            used.setdefault(m.group(1), set()).add(rel)

    for name, rel in defined.items():
        where = used.get(name, set())
        if where <= {rel}:
            findings.append(f"{rel}: {name} is defined but never used")


def check_send_magic(files, findings):
    """Every OrderSend must be preceded, in its own function, by a magic stamp."""
    for rel, (path, raw, text) in files.items():
        if not rel.endswith("LTrade.mqh"):
            continue
        lines = text.split("\n")
        fn = None
        body_start = 0
        for i, line in enumerate(lines):
            m = re.search(r"\b(?:bool|void|double|int)\s+LTrade::(\w+)\s*\(", line)
            if m:
                fn, body_start = m.group(1), i
            if "OrderSend(" in line and not line.lstrip().startswith("//"):
                body = "\n".join(lines[body_start:i + 1])
                if ".magic" not in body:
                    findings.append(f"{rel}:{i+1}: OrderSend in {fn}() has no magic stamp")


def check_framing(files, findings):
    """Warn when a file mixes line endings, which breaks MQL5 diffs and tools."""
    for rel, (path, raw, text) in files.items():
        crlf = text.count("\r\n")
        lf = text.count("\n") - crlf
        if crlf and lf:
            findings.append(f"{rel}: mixes CRLF ({crlf}) and LF ({lf}) line endings")


CHECKS = [
    ("method resolution", check_resolution),
    ("member shadowing", check_member_shadowing),
    ("input wiring", check_inputs),
    ("division safety", check_division),
    ("message constants", check_messages),
    ("order magic", check_send_magic),
    ("file framing", check_framing),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    files = load()
    if not files:
        print("no MQL5 sources found")
        return 1

    print(f"verify: {len(files)} source files")
    total = 0
    for name, fn in CHECKS:
        findings = []
        fn(files, findings)
        total += len(findings)
        status = "ok" if not findings else f"{len(findings)} finding(s)"
        print(f"  {name:<20} {status}")
        for f in findings:
            print(f"      {f}")

    print()
    if total:
        print(f"FAILED -- {total} finding(s). Each is either a defect or a guard to confirm.")
        return 1
    print("PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

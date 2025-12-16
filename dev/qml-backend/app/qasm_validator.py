import re
from typing import List, Dict, Any

from transpiler.gate_map import GATE_MAP


def _normalize_lines(qasm: str) -> List[str]:
    # Strip comments and blank lines
    lines = []
    for raw in qasm.splitlines():
        ln = raw.strip()
        # Remove C-style // comments
        ln = re.sub(r"//.*$", "", ln).strip()
        if not ln:
            continue
        lines.append(ln)
    return lines


def validate_qasm3(qasm: str) -> Dict[str, Any]:
    """Run a lightweight validation of an OpenQASM 3.0 string.

    This is a heuristic validator — it checks for common structural issues
    and reports errors/warnings. It does not fully parse QASM but is useful
    to catch obvious export problems.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not qasm or not isinstance(qasm, str) or qasm.strip() == "":
        errors.append("Empty QASM text")
        return {"valid": False, "errors": errors, "warnings": warnings}

    text = qasm.strip()
    # Basic header check
    if not re.search(r"OPENQASM\s+3\.0\s*;", text, re.IGNORECASE):
        warnings.append("Missing or malformed OPENQASM 3.0 header (expected 'OPENQASM 3.0;')")

    lines = _normalize_lines(text)

    # Check for qubit/bit declarations
    has_qubit_decl = any(re.search(r"\bqubit\s*\[\s*\d+\s*\]\s+\w+\s*;", ln) for ln in lines)
    if not has_qubit_decl:
        warnings.append("No qubit[...] declaration found. QASM3 requires qubit declaration (e.g. 'qubit[3] q;')")

    # Check statements end with semicolon (naive)
    for i, ln in enumerate(lines, start=1):
        # include statements may or may not end with semicolon, but in our code they should
        if not ln.endswith(";"):
            errors.append(f"Line {i}: statement does not end with ';' -> '{ln}'")

    # Validate measure syntax occurrences
    for i, ln in enumerate(lines, start=1):
        if "measure" in ln.lower():
            if not re.search(r"c\s*\[\s*\d+\s*\]\s*=\s*measure\s+q\s*\[\s*\d+\s*\]\s*;", ln):
                warnings.append(f"Line {i}: measure statement may be malformed: '{ln}'")

    # Check gate tokens against known map where possible
    known_gates = set(GATE_MAP.values())
    # also allow lowercase variants and stdgates names
    known_gates |= {g.lower() for g in known_gates}

    gate_token_re = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\b")
    for i, ln in enumerate(lines, start=1):
        m = gate_token_re.match(ln)
        if m:
            tok = m.group(1)
            # skip OPENQASM/include/qubit/bit and declarations
            if tok.lower() in ("openqasm", "include", "qubit", "bit", "c", "let", "const"):
                continue
            # if it's a known gate or assignment (c[0] = ...), skip
            if tok.lower() not in known_gates and not re.match(r"c\[", ln):
                # Treat as warning rather than error — QASM can define custom gates
                warnings.append(f"Line {i}: unknown or unrecognized token '{tok}' — might be a custom gate or a syntax issue")

    valid = len(errors) == 0
    return {"valid": valid, "errors": errors, "warnings": warnings}

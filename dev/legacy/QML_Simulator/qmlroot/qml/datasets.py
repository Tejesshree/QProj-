# qmlroot/qml/datasets.py
from __future__ import annotations
import csv
from typing import List, Dict, Tuple

def load_csv_rows(csv_path: str):
    """Load CSV with automatic delimiter sniffing (; or ,)."""
    import csv
    with open(csv_path, "r", encoding="utf-8") as f:
        sample = f.read(2048)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,")
        except csv.Error:
            dialect = csv.excel  # default to comma
        reader = csv.DictReader(f, dialect=dialect)
        return [row for row in reader]

def build_minmax_scaler(rows: List[Dict[str, str]], columns: List[str]) -> Dict[str, Tuple[float, float]]:
    """Return {col: (min, max)} using numeric cast; ignores non-numeric rows."""
    mins, maxs = {}, {}
    for col in columns:
        vals = []
        for r in rows:
            v = r.get(col, None)
            if v is None or v == "":
                continue
            try:
                vals.append(float(v))
            except Exception:
                pass
        if not vals:
            mins[col] = 0.0
            maxs[col] = 1.0
        else:
            mins[col] = min(vals)
            maxs[col] = max(vals)
    return {c: (mins[c], maxs[c]) for c in columns}

def minmax_scale_row(row: Dict[str, str], cols: List[str], scaler: Dict[str, Tuple[float, float]]) -> List[float]:
    """Return a normalized list in the same order as cols, values in [0,1]."""
    out = []
    for c in cols:
        v = row.get(c, None)
        try:
            x = float(v)
        except Exception:
            x = 0.0
        lo, hi = scaler[c]
        if hi > lo:
            z = (x - lo) / (hi - lo)
        else:
            z = 0.0
        # clamp to [0,1] just in case
        z = 0.0 if z < 0 else (1.0 if z > 1.0 else z)
        out.append(z)
    return out

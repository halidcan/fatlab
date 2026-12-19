"""Export data/processed/*.csv to compact column-oriented JSON for the website.

Categorical columns are stored as an index into a lookup list; numbers are
rounded to 5 significant figures. Output goes to docs/data/.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

P = Path("data/processed")
OUT = Path("docs/data")

CAT = ["dataset", "source_id", "series_id", "material_class", "material", "process",
       "condition", "detail", "environment", "specimen", "specimen_type", "joint",
       "primary_load", "secondary_load", "load_case", "phase_source", "test_id", "loading", "failure_location", "notes"]
TABLES = {
    "sn": ["dataset", "source_id", "series_id", "material_class", "material", "process",
           "condition", "detail", "R", "stress_range_MPa", "N", "runout", "thickness_mm",
           "fy_MPa", "uts_MPa", "kt", "temp_C", "environment", "loading", "failure_location", "notes"],
    "en": ["dataset", "source_id", "series_id", "material_class", "material", "process",
           "condition", "R", "strain_amp", "N", "runout", "E_GPa", "fy_MPa", "uts_MPa",
           "temp_C", "environment"],
    "dadn": ["dataset", "source_id", "series_id", "material_class", "material", "process",
             "condition", "R", "dK_MPa_sqrtm", "dadN_m_per_cycle", "specimen", "temp_C",
             "environment"],
    "mx": ["dataset", "source_id", "series_id", "specimen_type", "material", "joint", "primary_load",
           "secondary_load", "load_case", "d1_nom_MPa", "d2_nom_MPa", "R1", "R2", "phase_deg",
           "phase_source", "N", "runout", "stress_relieved", "thickness_mm", "test_id", "freq_ratio",
           "fy_MPa", "mean1_MPa", "mean2_MPa", "d3_MPa", "mean3_MPa", "phase3_deg", "d4_MPa",
           "mean4_MPa", "phase4_deg", "notes"],
}


def sig(x, n=5):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    if x == 0:
        return 0
    return float(f"{x:.{n}g}")


def export(name: str, cols: list[str]):
    df = pd.read_csv(P / f"{name}.csv", low_memory=False)
    if name == "sn":
        # specimen loading of the gusset database (first part of its notes), for colouring and sketches
        ono = df["dataset"].eq("Ono2021-gusset")
        df["loading"] = df["notes"].where(ono).str.split(";").str[0]
        df["failure_location"] = df["failure_location"].fillna("not stated")
    out = {"n": len(df), "cols": {}, "lookup": {}}
    for c in cols:
        s = df[c]
        if c in CAT:
            s = s.fillna("").astype(str)
            codes, uniques = pd.factorize(s, sort=True)
            out["lookup"][c] = list(uniques)
            out["cols"][c] = codes.tolist()
        elif c in ("runout", "stress_relieved"):
            out["cols"][c] = [None if pd.isna(v) else int(v) for v in s]
        else:
            out["cols"][c] = [sig(v) for v in pd.to_numeric(s, errors="coerce")]
    (OUT / f"{name}.json").write_text(json.dumps(out, separators=(",", ":")))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cols in TABLES.items():
        export(name, cols)
    src = pd.read_csv(P / "sources.csv").fillna("")
    src["year"] = src["year"].apply(lambda v: int(float(v)) if str(v).strip() not in ("", "nan") else "")
    (OUT / "sources.json").write_text(json.dumps(src.to_dict(orient="records"), separators=(",", ":"),
                                                 ensure_ascii=False))
    (OUT / "datasets.json").write_text((P / "datasets.json").read_text())
    (OUT / "mx_geometry.json").write_text(json.dumps(json.loads((P / "mx_geometry.json").read_text()),
                                                     separators=(",", ":"), ensure_ascii=False))
    cat = pd.read_csv(P / "mx_catalogue.csv").fillna("")
    cat["year"] = cat["year"].apply(lambda v: int(float(v)) if str(v).strip() not in ("", "nan") else "")
    keep = ["author", "title", "year", "specimen", "condition", "thickness", "seam", "load_1", "R_1",
            "load_2", "R_2", "phase", "load_ratio", "material", "in_fatlas"]
    (OUT / "mx_catalogue.json").write_text(json.dumps(cat[keep].to_dict(orient="records"),
                                                      separators=(",", ":"), ensure_ascii=False))
    summary = {"sources": len(src)}
    for name in TABLES:
        df = pd.read_csv(P / f"{name}.csv", low_memory=False)
        summary[name] = {"points": len(df), "series": int(df["series_id"].nunique()),
                         "by_class": df["material_class"].value_counts().to_dict()}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    for f in sorted(OUT.glob("*.json")):
        print(f, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()

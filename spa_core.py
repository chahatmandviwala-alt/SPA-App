from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pandas as pd


@dataclass(frozen=True)
class ColNames:
    name: str = "Name"
    rt: str = "Time"
    quantity: str = "Quantity"


def _to_float_series(s: pd.Series) -> pd.Series:
    cleaned = (
        s.astype(str)
        .str.strip()
        .str.replace("\u00a0", " ", regex=False)
        .str.replace(",", ".", regex=False)
        .str.replace(r"[^0-9eE\.\-+]", "", regex=True)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _is_unknown(name: str) -> bool:
    return bool(re.match(r"^\s*unknown\b", str(name).strip(), flags=re.IGNORECASE))


def load_species_rt_from_guess(rt_guess_xlsx: str) -> List[Tuple[str, float]]:
    xls = pd.ExcelFile(rt_guess_xlsx)
    first_sheet = xls.sheet_names[0]
    df = pd.read_excel(rt_guess_xlsx, sheet_name=first_sheet)

    required = ["Peak Name", "RT [min]"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"RT guess file is missing required columns {missing}. Found: {list(df.columns)}"
        )

    work = pd.DataFrame(
        {
            "Peak Name": df["Peak Name"].astype(str).str.strip(),
            "RT [min]": _to_float_series(df["RT [min]"]),
        }
    ).dropna(subset=["Peak Name", "RT [min]"])

    species_rt = list(work[["Peak Name", "RT [min]"]].itertuples(index=False, name=None))
    if not species_rt:
        raise ValueError("RT guess file did not contain any usable Peak Name / RT [min] rows.")

    return species_rt


def build_summary(
    input_xlsx: str,
    output_xlsx: str,
    species_rt: List[Tuple[str, float]],
    summary_sheet_name: str = "Summary",
    columns: ColNames = ColNames(),
    between_inclusive: bool = False,
    include_unknowns_after_last: bool = True,
) -> pd.DataFrame:
    species_rt = sorted(species_rt, key=lambda x: x[1])
    species_names = [n for n, _ in species_rt]
    species_times = [t for _, t in species_rt]

    out_cols: List[str] = []
    unk_counter = 0

    for i, sp in enumerate(species_names):
        out_cols.append(sp)
        if i < len(species_names) - 1:
            out_cols.append(f"UNKNOWN{unk_counter}")
            unk_counter += 1

    if include_unknowns_after_last:
        out_cols.append(f"UNKNOWN{unk_counter}")

    xls = pd.ExcelFile(input_xlsx)
    sheet_names = [s for s in xls.sheet_names if s != summary_sheet_name]

    row_values = []
    row_index = []

    for sh in sheet_names:
        df = pd.read_excel(input_xlsx, sheet_name=sh)

        if df is None or df.empty:
            row_values.append([0.0] * len(out_cols))
            row_index.append(sh)
            continue

        required = [columns.name, columns.rt, columns.quantity]
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError(
                f"Sheet '{sh}' missing required columns {missing}. Found: {list(df.columns)}"
            )

        work = pd.DataFrame(
            {
                "Name": df[columns.name].astype(str).str.strip(),
                "RT": _to_float_series(df[columns.rt]),
                "Quantity": _to_float_series(df[columns.quantity]),
            }
        ).dropna(subset=["RT"])

        species_qty: Dict[str, float] = {}
        for sp in species_names:
            mask = work["Name"].str.fullmatch(re.escape(sp), case=False, na=False)
            species_qty[sp] = float(work.loc[mask, "Quantity"].fillna(0).sum())

        unk_mask = work["Name"].apply(_is_unknown)

        def unknown_window_sum(lo: Optional[float], hi: Optional[float]) -> float:
            w = unk_mask
            if lo is not None:
                w = w & (work["RT"] >= lo if between_inclusive else work["RT"] > lo)
            if hi is not None:
                w = w & (work["RT"] <= hi if between_inclusive else work["RT"] < hi)
            return float(work.loc[w, "Quantity"].fillna(0).sum())

        vals: List[float] = []
        for i, sp in enumerate(species_names):
            vals.append(species_qty.get(sp, 0.0))
            if i < len(species_names) - 1:
                vals.append(unknown_window_sum(species_times[i], species_times[i + 1]))

        if include_unknowns_after_last:
            vals.append(unknown_window_sum(species_times[-1], None))

        if len(vals) != len(out_cols):
            raise RuntimeError(f"Internal error: row length {len(vals)} != columns {len(out_cols)}")

        row_values.append(vals)
        row_index.append(sh)

    summary_df = pd.DataFrame(row_values, index=row_index, columns=out_cols).fillna(0.0)
    summary_df.index.name = "Sheet"

    with pd.ExcelWriter(output_xlsx, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name=summary_sheet_name, index=True)

    return summary_df

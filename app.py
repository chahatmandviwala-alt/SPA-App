from __future__ import annotations

import os
import tempfile
from pathlib import Path

import streamlit as st

from spa_core import build_summary, load_species_rt_from_guess


st.set_page_config(page_title="SPA Summary Builder", layout="wide")


def save_uploaded_file(uploaded_file, destination_path: str) -> None:
    with open(destination_path, "wb") as f:
        f.write(uploaded_file.getbuffer())


def make_output_filename(data_filename: str) -> str:
    stem = Path(data_filename).stem
    return f"{stem}_summary.xlsx"


st.title("SPA Excel Reprocessor")
st.write(
    "Upload the retention-time guess workbook and the main Excel data workbook. "
    "The app runs the same summary-generation logic as the uploaded Python script and returns the processed Excel file."
)

with st.expander("Expected input format", expanded=False):
    st.markdown(
        """
        **Retention times file**
        - First sheet must contain `Peak Name` and `RT [min]`

        **Main data file**
        - Each sheet to process must contain `Name`, `Time`, and `Quantity`
        - The app skips a sheet named `Summary`
        - Output uses strict RT-between matching for UNKNOWN peaks and includes an UNKNOWN bucket after the last species
        """
    )

rt_file = st.file_uploader("Upload retention_times_guess.xlsx", type=["xlsx"])
data_file = st.file_uploader("Upload data workbook", type=["xlsx"])

process_clicked = st.button("Process files", type="primary", disabled=not (rt_file and data_file))

if process_clicked and rt_file and data_file:
    with st.spinner("Processing workbook..."):
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                rt_path = os.path.join(tmpdir, rt_file.name)
                data_path = os.path.join(tmpdir, data_file.name)
                output_name = make_output_filename(data_file.name)
                output_path = os.path.join(tmpdir, output_name)

                save_uploaded_file(rt_file, rt_path)
                save_uploaded_file(data_file, data_path)

                species_rt = load_species_rt_from_guess(rt_path)
                summary_df = build_summary(
                    input_xlsx=data_path,
                    output_xlsx=output_path,
                    species_rt=species_rt,
                    summary_sheet_name="Summary",
                    include_unknowns_after_last=True,
                    between_inclusive=False,
                )

                with open(output_path, "rb") as f:
                    output_bytes = f.read()

            st.success("Processing complete.")
            st.subheader("Summary preview")
            st.dataframe(summary_df, use_container_width=True)

            st.download_button(
                label="Download processed workbook",
                data=output_bytes,
                file_name=output_name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        except Exception as exc:
            st.error(f"Processing failed: {exc}")

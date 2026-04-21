# SPA Streamlit App

This app converts the uploaded Excel reprocessing workflow into a Streamlit interface.

## What it does

- Upload a retention-time guess workbook (`retention_times_guess.xlsx` style)
- Upload the main data workbook (`430_251202_POF.xlsx` style)
- Run the same summary-generation logic as the original `SPA.py`
- Download the processed workbook as `*_summary.xlsx`

## Expected inputs

### 1) Retention time guess workbook
The first sheet must contain these columns:
- `Peak Name`
- `RT [min]`

### 2) Main data workbook
Each sheet to be processed must contain these columns:
- `Name`
- `Time`
- `Quantity`

A sheet named `Summary` is ignored.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository.
2. Upload these files:
   - `app.py`
   - `requirements.txt`
   - `README.md`
3. In Streamlit Community Cloud, create a new app from that repository.
4. Set the main file path to `app.py`.
5. Deploy.

## Notes

- The processing logic keeps the same core behavior as the uploaded Python script.
- Unknown peaks are summed strictly between adjacent RT values.
- An additional UNKNOWN bucket is included after the last species.
- The output workbook contains the generated `Summary` sheet.

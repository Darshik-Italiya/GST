from fastapi import FastAPI
import pandas as pd
import numpy as np

app = FastAPI()

sales_return_excel_path = "app/files/tcs_sales_return.xlsx"
sales_excel_path = "app/files/tcs_sales.xlsx"
combined_csv_path = "app/files/combined_cleaned_sales.csv"


def clean_data():
    try:
        # Read Excel files
        df_returns = pd.read_excel(sales_return_excel_path)
        df_sales = pd.read_excel(sales_excel_path)

        # Normalize column names
        df_sales.columns = (
            df_sales.columns.str.strip().str.lower().str.replace(" ", "_")
        )
        df_returns.columns = (
            df_returns.columns.str.strip().str.lower().str.replace(" ", "_")
        )

        # Add 'type' column
        df_sales["type"] = "sale"
        df_returns["type"] = "return"

        if "cancel_return_date" not in df_sales.columns:
            df_sales["cancel_return_date"] = pd.NaT

        all_columns = set(df_sales.columns).union(set(df_returns.columns))
        for col in all_columns:
            if col not in df_sales.columns:
                df_sales[col] = pd.NA
            if col not in df_returns.columns:
                df_returns[col] = pd.NA

        for col in ["order_date", "cancel_return_date"]:
            if col in df_sales.columns:
                df_sales[col] = pd.to_datetime(df_sales[col], errors="coerce")
            if col in df_returns.columns:
                df_returns[col] = pd.to_datetime(df_returns[col], errors="coerce")

        df_sales = df_sales.drop_duplicates(subset=["sub_order_num"])
        df_returns = df_returns.drop_duplicates(subset=["sub_order_num"])

        numeric_cols = [
            "quantity",
            "gst_rate",
            "total_taxable_sale_value",
            "tax_amount",
            "total_invoice_value",
            "taxable_shipping",
        ]
        for col in numeric_cols:
            if col in df_sales.columns:
                df_sales[col] = df_sales[col].fillna(0)
            if col in df_returns.columns:
                df_returns[col] = df_returns[col].fillna(0)

        negative_cols = [
            "quantity",
            "total_taxable_sale_value",
            "tax_amount",
            "total_invoice_value",
            "taxable_shipping",
        ]
        for col in negative_cols:
            if col in df_returns.columns:
                df_returns[col] = -df_returns[col]

        df_combined = pd.concat([df_sales, df_returns], ignore_index=True)

        if "order_date" in df_combined.columns:
            df_combined = df_combined.sort_values(by="order_date")

        df_combined = df_combined.loc[:, ~df_combined.columns.str.contains("^Unnamed")]

        # Save combined cleaned data as CSV
        df_combined.to_csv(combined_csv_path, index=False)

        return df_combined

    except Exception:
        return pd.DataFrame()


try:
    combined_df = clean_data()
except Exception:
    combined_df = pd.DataFrame()


def detect_state_column(df):
    candidates = [col for col in df.columns if "state" in col]
    return candidates[0] if candidates else None


@app.get("/sales_data")
def get_sales_data():
    if combined_df.empty:
        return {"error": "Data loading failed."}
    df_cleaned = combined_df.replace({np.nan: None, pd.NaT: None})
    return df_cleaned.to_dict(orient="records")


# @app.get("/summary")
# def get_summary():
#     if combined_df.empty:
#         return {"error": "Data loading failed."}

#     state_col = detect_state_column(combined_df)
#     if not state_col:
#         return {"error": "No state column found in data."}

#     required_cols = [state_col, "month_number", "total_invoice_value"]
#     missing_cols = [col for col in required_cols if col not in combined_df.columns]
#     if missing_cols:
#         return {"error": f"Missing columns in data: {missing_cols}"}

#     summary = (
#         combined_df.groupby([state_col, "month_number"])["total_invoice_value"]
#         .sum()
#         .reset_index()
#     )
#     summary = summary.replace({np.nan: None, pd.NaT: None})
#     return summary.to_dict(orient="records")

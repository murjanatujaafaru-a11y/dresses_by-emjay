import streamlit as st
import pandas as pd
from datetime import date
import os

st.set_page_config(page_title="Sales Tracker | Dresses by Emjay", layout="wide")

CSV_FILE = "sales_data.csv"
MONTH_ORDER = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
COLUMNS = ["Date", "Month", "Year", "Customer_Name", "RTW_Quantity", "Type", "Amount"]

# Load existing sales or create a fresh table
def load_data():
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        # Ensure older CSV files without Customer_Name still load smoothly
        if "Customer_Name" not in df.columns:
            df["Customer_Name"] = "Walk-in"
        df["Date"] = pd.to_datetime(df["Date"]).dt.date
        return df[COLUMNS]
    return pd.DataFrame(columns=COLUMNS)

def save_data(df):
    df.to_csv(CSV_FILE, index=False)

st.title("Dresses by Emjay — Sales Tracker")
st.caption("Log your ready-to-wear and custom sales to track monthly revenue automatically.")

df = load_data()

# --- 1. ADD NEW SALE FORM ---
with st.expander("➕ Record a New Sale", expanded=True):
    with st.form("sale_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)

        with col1:
            sale_date = st.date_input("Date", value=date.today())
            month = sale_date.strftime("%B")
            year = sale_date.year
            st.caption(f"Auto-tagged as: **{month} {year}**")

        with col2:
            garment_type = st.selectbox(
                "Type of Garment",
                [
                    "Umbrella Boubou",
                    "Abaya",
                    "material lace",
                    "Marble throwover",
                    "Couscous Edit",
                    "Bespoke / Custom",
                    "Other"
                ]
            )
            rtw_qty = st.number_input("Number of Ready-to-Wear", min_value=0, step=1, value=1)

        with col3:
            customer_name = st.text_input("Customer Name (Optional)", placeholder="Leave blank for walk-in")
            amount = st.number_input("Amount (₦)", min_value=0.0, step=1000.0, format="%.2f")

        submitted = st.form_submit_button("Save Sale Entry", use_container_width=True)

        if submitted:
            name_to_save = customer_name.strip() if customer_name.strip() else "Walk-in"
            new_entry = pd.DataFrame([{
                "Date": sale_date,
                "Month": month,
                "Year": year,
                "Customer_Name": name_to_save,
                "RTW_Quantity": int(rtw_qty),
                "Type": garment_type,
                "Amount": float(amount)
            }])
            df = pd.concat([df, new_entry], ignore_index=True)
            save_data(df)
            st.success(f"Saved: {rtw_qty} × {garment_type} for {name_to_save} — ₦{amount:,.2f} ({month} {year})")
            st.rerun()

# --- 2. MONTHLY SUMMARY ---
st.divider()
st.subheader("Monthly Sales Summary")

if df.empty:
    st.info("No sales recorded yet. Add your first sale above to see your monthly breakdown.")
else:
    available_years = sorted(df["Year"].unique(), reverse=True)
    selected_year = st.selectbox("Select Year", available_years)

    year_df = df[df["Year"] == selected_year].copy()

    # Key metrics for the selected year
    m1, m2, m3 = st.columns(3)
    m1.metric(f"Total Revenue ({selected_year})", f"₦{year_df['Amount'].sum():,.2f}")
    m2.metric(f"Total Ready-to-Wear Sold ({selected_year})", int(year_df["RTW_Quantity"].sum()))
    m3.metric(f"Total Entries ({selected_year})", len(year_df))

    # Build full Jan–Dec summary table
    grouped = year_df.groupby("Month", as_index=False).agg(
        RTW_Quantity=("RTW_Quantity", "sum"),
        Total_Amount=("Amount", "sum")
    )
    monthly_summary = pd.DataFrame({"Month": MONTH_ORDER}).merge(grouped, on="Month", how="left").fillna(0)
    monthly_summary["RTW_Quantity"] = monthly_summary["RTW_Quantity"].astype(int)

    # Display chart & table in tabs
    tab_chart, tab_table = st.tabs(["📊 Monthly Chart", "📋 Monthly Table"])

    with tab_chart:
        chart_data = monthly_summary.set_index("Month")["Total_Amount"]
        st.bar_chart(chart_data)

    with tab_table:
        display_summary = monthly_summary.copy()
        display_summary["Total_Amount"] = display_summary["Total_Amount"].apply(lambda x: f"₦{x:,.2f}")
        display_summary.columns = ["Month", "No. of Ready-to-Wear", "Total Sales (₦)"]
        st.dataframe(display_summary, use_container_width=True, hide_index=True)

    # --- 3. FULL SALES LOG & EXPORT ---
    st.divider()
    st.subheader("All Sales Entries")

    log_df = df.sort_values(by="Date", ascending=False).copy()
    log_df["Amount"] = log_df["Amount"].apply(lambda x: f"₦{x:,.2f}")
    log_df.columns = ["Date", "Month", "Year", "Customer Name", "No. of Ready-to-Wear", "Type", "Amount (₦)"]
    st.dataframe(log_df, use_container_width=True, hide_index=True)

    col_dl, col_del = st.columns([2, 1])
    with col_dl:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Sales CSV",
            data=csv_bytes,
            file_name="dresses_by_emjay_sales.csv",
            mime="text/csv"
        )
    with col_del:
        if st.button("🗑️ Delete Last Entry"):
            if not df.empty:
                df = df.iloc[:-1]
                save_data(df)
                st.warning("Removed the last sales entry.")
                st.rerun()
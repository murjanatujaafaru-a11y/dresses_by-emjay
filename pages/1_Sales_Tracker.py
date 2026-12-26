import streamlit as st
import pandas as pd
from datetime import date
import os

st.set_page_config(page_title="Sales & Profit Tracker | Dresses by Emjay", layout="wide")

CSV_FILE = "sales_data.csv"
MONTH_ORDER = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
COLUMNS = [
    "Date", "Month", "Year", "Customer_Name",
    "RTW_Quantity", "Type", "Amount", "Cost", "Profit"
]

# Load existing sales or create a fresh table
def load_data():
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        # Keep older CSV files compatible
        if "Customer_Name" not in df.columns:
            df["Customer_Name"] = "Walk-in"
        if "Cost" not in df.columns:
            df["Cost"] = 0.0
        if "Profit" not in df.columns:
            df["Profit"] = df["Amount"] - df["Cost"]
        df["Date"] = pd.to_datetime(df["Date"]).dt.date
        return df[COLUMNS]
    return pd.DataFrame(columns=COLUMNS)

def save_data(df):
    df.to_csv(CSV_FILE, index=False)

st.title("Dresses by Emjay — Sales & Profit Tracker")
st.caption("Log your sales and production costs to automatically track monthly revenue and profit.")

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
            customer_name = st.text_input("Customer Name (Optional)", placeholder="Leave blank for walk-in")

        with col2:
            garment_type = st.selectbox(
                "Type of Garment",
                [
                    "Umbrella Boubou",
                    "Abaya",
                    "Marble Throwover",
                    "Matching Set",
                    "Couscous Edit",
                    "Bespoke / Custom",
                    "Other"
                ]
            )
            rtw_qty = st.number_input("Number of Ready-to-Wear", min_value=0, step=1, value=1)

        with col3:
            amount = st.number_input("Selling Price / Amount (₦)", min_value=0.0, step=1000.0, format="%.2f")
            cost = st.number_input("Cost to Make (₦)", min_value=0.0, step=500.0, format="%.2f")

        submitted = st.form_submit_button("Save Sale Entry", use_container_width=True)

        if submitted:
            name_to_save = customer_name.strip() if customer_name.strip() else "Walk-in"
            profit = float(amount) - float(cost)
            new_entry = pd.DataFrame([{
                "Date": sale_date,
                "Month": month,
                "Year": year,
                "Customer_Name": name_to_save,
                "RTW_Quantity": int(rtw_qty),
                "Type": garment_type,
                "Amount": float(amount),
                "Cost": float(cost),
                "Profit": profit
            }])
            df = pd.concat([df, new_entry], ignore_index=True)
            save_data(df)
            st.success(
                f"Saved: {rtw_qty} × {garment_type} for {name_to_save} — "
                f"Revenue: ₦{amount:,.2f} | Cost: ₦{cost:,.2f} | Profit: ₦{profit:,.2f}"
            )
            st.rerun()

# --- 2. MONTHLY SUMMARY ---
st.divider()
st.subheader("Monthly Sales & Profit Summary")

if df.empty:
    st.info("No sales recorded yet. Add your first sale above to see your monthly breakdown.")
else:
    available_years = sorted(df["Year"].unique(), reverse=True)
    selected_year = st.selectbox("Select Year", available_years)

    year_df = df[df["Year"] == selected_year].copy()

    # Key metrics for the selected year
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Total Revenue ({selected_year})", f"₦{year_df['Amount'].sum():,.2f}")
    m2.metric(f"Total Cost ({selected_year})", f"₦{year_df['Cost'].sum():,.2f}")
    m3.metric(f"Total Profit ({selected_year})", f"₦{year_df['Profit'].sum():,.2f}")
    m4.metric(f"Ready-to-Wear Sold ({selected_year})", int(year_df["RTW_Quantity"].sum()))

    # Build full Jan–Dec summary table
    grouped = year_df.groupby("Month", as_index=False).agg(
        RTW_Quantity=("RTW_Quantity", "sum"),
        Total_Amount=("Amount", "sum"),
        Total_Cost=("Cost", "sum"),
        Total_Profit=("Profit", "sum")
    )
    monthly_summary = pd.DataFrame({"Month": MONTH_ORDER}).merge(grouped, on="Month", how="left").fillna(0)
    monthly_summary["RTW_Quantity"] = monthly_summary["RTW_Quantity"].astype(int)

    # Display chart & table in tabs
    tab_chart, tab_table = st.tabs(["📊 Monthly Chart", "📋 Monthly Table"])

    with tab_chart:
        chart_data = monthly_summary.set_index("Month")[["Total_Amount", "Total_Profit"]]
        chart_data.columns = ["Revenue (₦)", "Profit (₦)"]
        st.bar_chart(chart_data)

    with tab_table:
        display_summary = monthly_summary.copy()
        for col in ["Total_Amount", "Total_Cost", "Total_Profit"]:
            display_summary[col] = display_summary[col].apply(lambda x: f"₦{x:,.2f}")
        display_summary.columns = [
            "Month", "No. of Ready-to-Wear",
            "Total Revenue (₦)", "Total Cost (₦)", "Gross Profit (₦)"
        ]
        st.dataframe(display_summary, use_container_width=True, hide_index=True)

    # --- 3. FULL SALES LOG & EXPORT ---
    st.divider()
    st.subheader("All Sales Entries")

    log_df = df.sort_values(by="Date", ascending=False).copy()
    for col in ["Amount", "Cost", "Profit"]:
        log_df[col] = log_df[col].apply(lambda x: f"₦{x:,.2f}")
    log_df.columns = [
        "Date", "Month", "Year", "Customer Name",
        "No. of Ready-to-Wear", "Type",
        "Amount (₦)", "Cost (₦)", "Profit (₦)"
    ]
    st.dataframe(log_df, use_container_width=True, hide_index=True)

    col_dl, col_del = st.columns([2, 1])
    with col_dl:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Sales & Profit CSV",
            data=csv_bytes,
            file_name="dresses_by_emjay_sales_profit.csv",
            mime="text/csv"
        )
    with col_del:
        if st.button("🗑️ Delete Last Entry"):
            if not df.empty:
                df = df.iloc[:-1]
                save_data(df)
                st.warning("Removed the last sales entry.")
                st.rerun()
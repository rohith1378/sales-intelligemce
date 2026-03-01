import sqlite3
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

# ============================
# DATABASE SETUP & DATA LOAD
# ============================

def load_sales_data(db_path="sales.db"):
    conn = sqlite3.connect(db_path, timeout=10)

    # Create table if not exists (UPDATED SCHEMA)
    # Using a try-except block to handle migration (simplest way: if schema mismatch, drop table)
    try:
        conn.execute("SELECT country FROM sales_data LIMIT 1")
    except sqlite3.OperationalError:
        # Schema mismatch or table doesn't exist, drop and recreate
        conn.execute("DROP TABLE IF EXISTS sales_data")
        
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sales_data (
            order_id INTEGER PRIMARY KEY,
            order_date DATE,
            customer_id INTEGER,
            country TEXT,
            state TEXT,
            product_category TEXT,
            sales_amount FLOAT,
            quantity INTEGER,
            lead_source TEXT
        )
    """)

    # Insert sample data if empty
    count = conn.execute("SELECT COUNT(*) FROM sales_data").fetchone()[0]
    if count == 0:
        sample_data = [
            # 2025 Data (Last Year)
            (1, '2025-01-10', 101, 'USA', 'California', 'Software', 12000, 2, 'Website'),
            (2, '2025-02-15', 102, 'India', 'Maharashtra', 'Hardware', 8000, 1, 'Email'),
            (3, '2025-03-20', 103, 'UK', 'London', 'Software', 15000, 3, 'Referral'),
            
            # 2026 Data (Current Year)
            (4, '2026-04-18', 104, 'USA', 'New York', 'Services', 10000, 2, 'Website'),
            (5, '2026-05-22', 105, 'India', 'Karnataka', 'Software', 18000, 4, 'Partner'),
            (6, '2026-06-30', 106, 'Germany', 'Berlin', 'Services', 14000, 2, 'Email'),
        ]
        conn.executemany("""
            INSERT INTO sales_data VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_data)
        conn.commit()

    df = pd.read_sql("SELECT * FROM sales_data", conn)
    conn.close()
    return df

def add_sales_record(order_date, country, state, product_category, sales_amount, quantity=1, lead_source='Website'):
    try:
        conn = sqlite3.connect("sales.db", timeout=10)
        # Generate a simple customer_id
        customer_id = np.random.randint(100, 999) 
        
        conn.execute("""
            INSERT INTO sales_data (order_date, customer_id, country, state, product_category, sales_amount, quantity, lead_source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (order_date, customer_id, country, state, product_category, float(sales_amount), int(quantity), lead_source))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        with open("debug.log", "a") as f:
            f.write(f"Error in add_sales_record: {str(e)}\n")
        print(f"Error adding record: {e}")
        return False

def delete_sales_record(order_id):
    """Delete a sales record from the database."""
    try:
        conn = sqlite3.connect("sales.db", timeout=10)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM sales_data WHERE order_id = ?', (order_id,))
        conn.commit()
        rowcount = cursor.rowcount
        conn.close()
        return rowcount > 0
    except Exception as e:
        print(f"Error deleting record: {e}")
        return False

def reset_all_data():
    """Clear all records from the sales_data table."""
    try:
        conn = sqlite3.connect("sales.db", timeout=10)
        conn.execute('DELETE FROM sales_data')
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error resetting data: {e}")
        return False



# ============================
# FEATURE ENGINEERING
# ============================

def preprocess_data(df):
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["month"] = df["order_date"].dt.to_period("M").astype(str)

    monthly_sales = (
        df.groupby("month")["sales_amount"]
        .sum()
        .reset_index()
        .rename(columns={"sales_amount": "revenue"})
    )

    monthly_sales["month_index"] = range(len(monthly_sales))
    return monthly_sales


# ============================
# MACHINE LEARNING MODEL
# ============================

def train_forecast_model(df):
    X = df[["month_index"]]
    y = df["revenue"]

    model = LinearRegression()
    model.fit(X, y)

    return model


# ============================
# FORECAST + CONFIDENCE INTERVAL
# ============================

def forecast_revenue(model, df, future_months=6):
    last_index = df["month_index"].max()
    last_revenue = df["revenue"].iloc[-1]
    
    future_index = np.arange(
        last_index + 1, last_index + future_months + 1
    ).reshape(-1, 1)

    predictions = model.predict(future_index)

    # Confidence interval (±10%)
    margin = predictions * 0.10

    # Target Revenue (5% MoM growth from last known revenue)
    targets = [last_revenue * (1.05 ** i) for i in range(1, future_months + 1)]

    forecast_df = pd.DataFrame({
        "Month": [f"Month {i}" for i in range(1, future_months + 1)],
        "Expected Revenue": predictions,
        "Lower Bound": predictions - margin,
        "Upper Bound": predictions + margin,
        "Target Revenue": targets
    })

    return forecast_df


# ============================
# KPI CALCULATIONS
# ============================

def get_dashboard_kpis(df):
    total_sales = df["sales_amount"].sum()
    order_count = len(df)
    aov = total_sales / order_count if order_count > 0 else 0
    
    # Preprocess for growth calculation
    monthly_sales = preprocess_data(df)
    last_actual_revenue = monthly_sales["revenue"].iloc[-1]
    
    # Forecast next month
    model = train_forecast_model(monthly_sales)
    forecast_df = forecast_revenue(model, monthly_sales, future_months=1)
    next_month_forecast = forecast_df["Expected Revenue"].iloc[0]
    
    projected_growth = ((next_month_forecast - last_actual_revenue) / last_actual_revenue) * 100 if last_actual_revenue > 0 else 0
    
    return {
        "total_sales": total_sales,
        "average_order_value": aov,
        "projected_growth": projected_growth
    }


# ============================
# SENSITIVITY ANALYSIS
# ============================

def sensitivity_analysis(base_revenue, conversion_change, deal_size_change):
    return base_revenue * (1 + conversion_change) * (1 + deal_size_change)

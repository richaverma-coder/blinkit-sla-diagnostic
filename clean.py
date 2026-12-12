import sqlite3
import pandas as pd


def main():
    # 1. Raw datasets load karein
    raw = pd.read_csv("orders_raw.csv")
    stores = pd.read_csv("dark_stores.csv")

    n_raw = len(raw)

    # 2. Exact duplicate rows hatayein
    df = raw.drop_duplicates().copy()
    n_dups_removed = n_raw - len(df)

    # 3. Test customer_id == 'test_01' hatayein
    df = df[df["customer_id"] != "test_01"].copy()
    n_test_removed = (n_raw - n_dups_removed) - len(df)

    # 4. City spelling fix & cluster add karne ke liye dark_stores se merge karein
    df = df.drop(columns=["city"]).merge(
        stores[["store_id", "city", "cluster"]],
        on="store_id",
        how="left",
    )

    # 5. Clean CSV aur SQLite DB save karein
    df.to_csv("orders_clean.csv", index=False)

    conn = sqlite3.connect("qc.db")
    df.to_sql("orders", conn, if_exists="replace", index=False)
    stores.to_sql("dark_stores", conn, if_exists="replace", index=False)
    conn.close()

    # 6. Reconciliation table print karein
    n_clean = len(df)
    n_cancelled = (df["status"] == "cancelled").sum()
    n_delivered = (df["status"] == "delivered").sum()

    print("=== DATA RECONCILIATION SUMMARY ===")
    print(f"Raw rows:               {n_raw}")
    print(f"Exact duplicates drop: -{n_dups_removed}")
    print(f"Test rows drop:        -{n_test_removed}")
    print(f"Clean rows:             {n_clean}")
    print("-" * 34)
    print(f"Cancelled orders:       {n_cancelled}")
    print(f"Delivered orders:       {n_delivered}")
    print(f"Total (Canc + Deliv):   {n_cancelled + n_delivered}")


if __name__ == "__main__":
    main()
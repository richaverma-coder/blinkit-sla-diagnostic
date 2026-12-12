import sqlite3
import pandas as pd


def clean(raw_path: str = "orders_raw.csv", stores_path: str = "dark_stores.csv") -> pd.DataFrame:
    raw = pd.read_csv(raw_path)
    stores = pd.read_csv(stores_path)

    df = raw.drop_duplicates().copy()
    df = df[df["customer_id"] != "test_01"].copy()

    df = df.drop(columns=["city"]).merge(
        stores[["store_id", "city", "cluster"]],
        on="store_id",
        how="left",
    )
    df.to_csv("orders_clean.csv", index=False)

    conn = sqlite3.connect("qc.db")
    df.to_sql("orders", conn, if_exists="replace", index=False)
    stores.to_sql("dark_stores", conn, if_exists="replace", index=False)
    conn.close()
    return df


def check(df: pd.DataFrame) -> None:
    assert len(df) == 20432, f"Expected 20432 clean rows, got {len(df)}"
    assert (df["customer_id"] != "test_01").all(), "Test rows still present"
    assert df["city"].notna().all(), "Missing city after join"
    assert df["cluster"].notna().all(), "Missing cluster after join"

    delivered = df[df["status"] == "delivered"]
    assert len(delivered) == 19772, f"Expected 19772 delivered rows, got {len(delivered)}"
    assert (delivered["delivery_minutes"] > 0).all(), "Non-positive delivery_minutes in delivered orders"


def summarize(df: pd.DataFrame) -> None:
    delivered = df[df["status"] == "delivered"].copy()
    sla_pct = (delivered["delivery_minutes"] <= 10).mean() * 100
    late_orders = int((delivered["delivery_minutes"] > 10).sum())

    print("=== PIPELINE SUMMARY ===")
    print(f"Total clean rows:     {len(df)}")
    print(f"Delivered orders:     {len(delivered)}")
    print(f"Late orders (>10m):   {late_orders}")
    print(f"Overall SLA (<=10m):  {sla_pct:.2f}%")


def main() -> None:
    df_clean = clean()
    check(df_clean)
    summarize(df_clean)


if __name__ == "__main__":
    main()
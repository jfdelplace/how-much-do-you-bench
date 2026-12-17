"""Where the raw zone of the lake lives. Loaders write here."""

LAKE_ROOT = "s3://lake/raw"

ORDERS_PATH = f"{LAKE_ROOT}/orders"
PAYMENTS_PATH = f"{LAKE_ROOT}/payments"
REFUNDS_PATH = f"{LAKE_ROOT}/refunds"


def write_partition(path: str, ds: str) -> None:
    print(f"writing {path}/dt={ds}")

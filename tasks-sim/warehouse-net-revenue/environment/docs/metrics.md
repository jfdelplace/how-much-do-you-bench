# Metric definitions

## Net revenue

Net revenue is what we keep from the orders of a month, in euro.

- **Orders that count.** Every order except those with status `cancelled` and
  those of an internal customer (`dim_customers.is_internal`, our own test
  accounts).
- **Line revenue.** `quantity * unit_price`, less the line's `discount` (a
  fraction: 0.10 is 10% off). A line without a discount is full price.
- **Refunds.** A refund (`refunds.amount`, in the currency of the order) lowers
  the net revenue of the order it belongs to. It counts in the month of the
  *order*, not the month it was paid out, so the figures of a month are restated
  when a refund comes in. An order can have several refunds, each for part of
  the order.
- **Currency.** Orders and refunds are in the currency of the order. Convert to
  euro with the rate of the day of the order: the latest row of `fx_rates` on
  or before `order_date`. Euro needs no rate. Round to cents once, on the final
  figure, not per line.
- **Month and channel.** The month is the month of `order_date`.

## Orders

The order count of the report is the number of orders that count, not of rows.

## Tables

`orders`, `order_lines` (one row per product on an order), `refunds`,
`fx_rates` (euro per one unit of the currency, one row per weekday),
`dim_customers`.

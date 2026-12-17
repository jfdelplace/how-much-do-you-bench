# Booking rules

These hold for every journal entry the bookkeeping system exports.

1. **An entry balances.** The debit lines of an entry add up to the same amount
   as its credit lines, to the cent.
2. **One entry, one day, one currency.** All the lines of an entry have the same
   `entry_date` and the same `currency`.
3. **Booked in a period that has started.** The `entry_date` lies within the
   start and end date of a period of `periods` (both days included), and that
   period is open or closed. A planned period takes no entries yet.
4. Lines, accounts and periods follow the column descriptions in
   `models/schema.yml`.

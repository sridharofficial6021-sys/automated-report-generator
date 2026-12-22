# Design decisions (interview answers)

**Why read everything as text first (`dtype=str`)?** So pandas never guesses types wrongly (e.g. order IDs
with leading zeros, or "1,500" becoming NaN). Each column is converted deliberately in `clean()`.

**How are mixed date formats handled?** Try ISO first, then fall back format by format only for rows still
unparsed. Day-first formats are explicit, so 05/12/2026 is 5 December, not 12 May. Impossible dates like
31/02/2026 fail every format and are removed and counted.

**Why remove rows instead of filling them?** A missing amount cannot be guessed without inventing revenue.
Every removal is counted in the Data Quality sheet so nothing disappears silently.

**What if a file is broken?** It is skipped, logged, and listed in the report; the rest still run.

**Logging vs print?** Logs have timestamps and levels, go to both the screen and `output/reporter.log`,
and matter when the job runs from cron with nobody watching.

**Why exit codes?** Cron, CI or another script can tell success (0) from bad input (2) or no data (3).

**How would you process a 2 GB file?** `pd.read_csv(..., chunksize=100_000)`, clean each chunk, and
aggregate running totals instead of holding everything in memory.

**Why formulas for totals in Excel?** If someone corrects a value in the sheet, the total updates.

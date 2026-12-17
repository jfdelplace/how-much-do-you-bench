---
name: dataframe-performance
description: Use for making pandas/Polars/PySpark/DuckDB jobs faster - vectorising, skewed joins, partition pruning, memory.
---
- First save the current output and time it (`time`); the new version must give identical output (same rows, order, dtypes, rounding) - compare with a diff or `assert_frame_equal` after the same sort.
- Polars/pandas: replace row loops, `apply`, `map_elements`, `iterrows` with column expressions (`pl.when().then()`, `str.*`, `dt.*`, joins, `group_by().agg()`); use lazy `scan_*` + filters so pruning happens; avoid Python UDFs.
- Read less: only the needed partitions/files/columns (path for the day, filter on the partition column, `columns=`). Handle a missing partition (empty result with the same header).
- PySpark skew: find the hot keys (`groupBy(key).count().orderBy(desc)`); broadcast the small side (`F.broadcast(df)`), enable AQE (`spark.sql.adaptive.enabled`, `spark.sql.adaptive.skewJoin.enabled`), or salt the hot key (add `salt = rand*N` on the big side, explode N salts on the small side, join on key+salt). Avoid `collect()`, UDFs, needless `repartition`.
- Do not cache results between runs unless asked; measure the speed-up on the real command.

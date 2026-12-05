# Performance Optimisation and 10x High-Volume Loading

## 1. Overview

This document describes the performance testing conducted for the Amazon Reviews Data Warehouse project.

The objective was to evaluate the Bronze loading and review-processing approach with a synthetic dataset ten times larger than the original review dataset.

The testing focused on:

- High-volume data upload.
- CTAS processing.
- Incremental review detection.
- Duplicate prevention on repeated processing.
- Execution time and bytes processed.

The benchmark was conducted in an isolated BigQuery Sandbox dataset so that synthetic test data and benchmark operations did not alter the main warehouse tables.

## 2. Testing environment

| Configuration | Value |
|---|---|
| Platform | Google BigQuery |
| Environment | BigQuery Sandbox |
| Performance dataset | `bronze_perf_test` |
| Dataset location | EU |
| Default table expiration | 7 days |
| Original review records | 278,677 |
| Synthetic 10x review records | 2,786,770 |

## 3. Generating and validating the 10x dataset

The original customer reviews file contains 278,677 records. A synthetic dataset was generated with ten times that number of records.

| Dataset | Records |
|---|---:|
| Original (1x) | 278,677 |
| Synthetic (10x) | 2,786,770 |

The synthetic copies used modified reviewer identifiers (with a performance-test suffix) so that the generated composite review keys were distinct.

The generated file was validated before upload:

- Total records: 2,786,770.
- Unique composite review keys: 2,786,770.
- Duplicate composite keys: 0.

The 10x file is synthetic benchmark data, not ten times more real Amazon customer reviews.

## 4. High-volume upload benchmark

| Metric | 1x dataset | 10x dataset |
|---|---:|---:|
| Records | 278,677 | 2,786,770 |
| Upload time | 75.64 seconds | 564.66 seconds |
| BigQuery table size | 118,745,765 bytes | 1,218,112,120 bytes |

### Observations

- The 10x dataset contained ten times as many records as the original.
- Its measured upload time was approximately 7.46 times the 1x upload time.
- The measured upload duration did not increase by exactly ten times.
- The 10x dataset was successfully uploaded to the isolated performance dataset.

These are measurements from the recorded benchmark runs, not a guaranteed throughput figure.

## 5. CTAS benchmark

CTAS means `CREATE TABLE AS SELECT`. It creates or replaces a table using the result of a query.

CTAS was used in the project workflow to rebuild a table from a query result after combining and deduplicating records.

| Metric | 1x dataset | 10x dataset |
|---|---:|---:|
| Records | 278,677 | 2,786,770 |
| Execution time | 5.79 seconds | 5.20 seconds |
| Bytes processed | 118,745,765 | 1,218,112,120 |
| Bytes billed | 119,537,664 | 1,218,445,312 |

### Observations

- CTAS completed for both tested dataset sizes.
- The 10x query processed substantially more data.
- The recorded 10x execution time was slightly lower than the recorded 1x execution time.

These are individual measurements. They do not prove that larger datasets generally process faster. Query timing can vary with caching, infrastructure conditions and execution variability.

## 6. Incremental loading and duplicate prevention

The review ingestion process uses a composite business key:

- `reviewerID`
- `asin`
- `unixReviewTime`

The incremental review process:

1. Loads incoming review records into a staging table.
2. Deduplicates the staged batch using the review business key.
3. Compares staged keys with keys already present in Bronze.
4. Materialises previously unseen reviews in a delta table.
5. Appends the delta to the target review table.
6. Repeats the key comparison to check that the same records are not appended again.

### Recorded incremental benchmark results

| Test | Result |
|---|---:|
| 10x read-only incremental check | 2.38 seconds |
| New rows found by read-only check | 0 |
| Bytes processed by read-only check | 260,567,400 |
| Rows in first full 10x delta | 2,786,770 |
| Delta creation time during full append test | 3.82 seconds |
| Append CopyJob time | 1.26 seconds |
| Second anti-join execution | 0.82 seconds |
| New rows found on second anti-join | 0 |

The second key comparison found no new rows after the first append. This demonstrates duplicate prevention for repeated processing of the same review keys in the benchmark.

It demonstrates idempotent review insertion for the tested input and key definition. It does not by itself establish exactly-once processing under concurrent runs or every possible source-data change.

## 7. Performance techniques implemented or evaluated

### 7.1 Incremental review loading

The loader identifies previously unseen review keys instead of appending the complete review snapshot every time. This avoids inserting the same review keys repeatedly.

### 7.2 Business-key deduplication

The review composite key (`reviewerID`, `asin`, `unixReviewTime`) is used to identify duplicate review records within the staged batch and against existing Bronze data.

### 7.3 Staging and delta tables

Incoming data is staged before the final review table is changed. A delta table contains only newly identified review records, separating identification from the append operation.

### 7.4 CTAS

CTAS rebuilds tables from query results. It was used as a practical alternative to row-level MERGE in the implemented BigQuery Sandbox workflow.

### 7.5 Isolated benchmark dataset

The separate `bronze_perf_test` dataset kept synthetic benchmark records away from the original Bronze, Silver and Gold warehouse tables. Its default table expiration was configured for seven days.

## 8. Benchmark limitations

The results should be interpreted with the following limitations:

- The 10x dataset is synthetic and does not represent additional real Amazon reviews.
- Benchmarks were conducted in BigQuery Sandbox.
- Upload and query timings are recorded individual runs, not statistical averages.
- Execution times can vary due to caching and infrastructure conditions.
- Concurrent ingestion jobs were not tested.
- The benchmark did not measure a complete 10x end-to-end pipeline across Bronze, Silver and Gold.
- Product metadata was not benchmarked at 10x.
- The benchmark does not establish a production throughput guarantee or a maximum scalability limit.

## 9. Conclusion

The benchmark demonstrated that the implemented BigQuery loading and review-processing approach handled a synthetic dataset containing 2,786,770 review records in the isolated performance environment.

The tests demonstrated:

- Generation and validation of a 10x review dataset.
- Successful upload of the high-volume file.
- CTAS processing at both tested data sizes.
- Incremental identification of previously unseen review keys.
- Zero new review keys on a repeated check after the first append.

The results provide practical evidence of high-volume loading and incremental review processing under the tested conditions. They should not be interpreted as a full production-scale or end-to-end Bronze-Silver-Gold performance test.

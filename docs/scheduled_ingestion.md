# Scheduled Bronze Ingestion

## 1. Overview

The project uses APScheduler, a Python scheduling library, to execute the existing Bronze ingestion script multiple times per day.

The scheduler reuses the existing incremental ingestion logic instead of implementing a separate loading process. Scheduling is kept separate from data loading.

## 2. Technology

| Technology | Purpose |
|---|---|
| Python | Runs the scheduling and ingestion scripts |
| APScheduler | Schedules ingestion executions |
| BigQuery Python Client | Connects the ingestion process to BigQuery |
| Python logging | Records execution information and errors |

## 3. Execution schedule

The scheduler is configured for three runs per day:

| Scheduled time | Timezone |
|---|---|
| 06:00 | Europe/Amsterdam |
| 12:00 | Europe/Amsterdam |
| 18:00 | Europe/Amsterdam |

The timezone uses Dutch local time and follows daylight-saving changes.

## 4. Implementation

The scheduler is implemented in:

`scripts/bronze/run_scheduled_ingestion.py`

It invokes the existing loader:

`scripts/bronze/load_bronze_bigquery.py`

For normal scheduled execution, the scheduler passes the `--load` argument to the loader. This reuses the existing validation, staging, incremental review loading and product metadata refresh logic.

The scheduler also provides a one-time `--test` mode. This calls the loader without `--load`, so the loader performs its dry-run validation and does not modify BigQuery.

## 5. Scheduling configuration

The implementation uses APScheduler's `BlockingScheduler` and `CronTrigger`.

| Setting | Purpose |
|---|---|
| `hour="6,12,18"` | Runs at 06:00, 12:00 and 18:00 |
| `minute=0` | Runs at the start of each scheduled hour |
| `timezone=Europe/Amsterdam` | Uses Dutch local time |
| `max_instances=1` | Prevents overlapping instances of this job |
| `coalesce=True` | Combines missed executions into one pending execution |
| `misfire_grace_time=3600` | Allows a missed execution to start within a one-hour grace period |

The scheduler remains active while its Python process is running. The computer must remain powered on and the process must remain active for scheduled jobs to execute.

## 6. Logging and error handling

Execution details are written to:

`logs/scheduled_ingestion.log`

The log records scheduler startup, job registration, execution mode, loader output, successful completion and process errors.

The loader runs as a subprocess. If it exits with a non-zero status, the scheduler logs the failure and re-raises the exception rather than reporting success.

Automatic retries are not configured in the current implementation.

## 7. Testing and validation

### Test 1: Dry-run execution

Command:

```powershell
python .\scripts\bronze\run_scheduled_ingestion.py --test
```

The test executes the existing loader without the `--load` argument.

Observed results:

| Validation | Result |
|---|---|
| Reviews CSV validation | Passed |
| Product metadata CSV validation | Passed |
| Customer reviews detected | 278,677 |
| Product metadata records detected | 23,033 |
| BigQuery modifications | None |

The loader reported:

`DRY RUN COMPLETE. No BigQuery changes were made.`

### Test 2: Scheduler startup

Command:

```powershell
python .\scripts\bronze\run_scheduled_ingestion.py
```

The console output confirmed that:

- The scheduler started.
- The ingestion job was registered.
- The configured times were displayed.
- The Europe/Amsterdam timezone was configured.

The scheduler was manually stopped before the next scheduled execution.

### Test 3: Log verification

The log file was inspected and contained both the earlier scheduler startup messages and the later dry-run execution details, including successful CSV validation and completion.

## 8. Testing limitations

The following have not been verified:

- A complete scheduled live ingestion against the main BigQuery Bronze tables.
- Successful execution of all three daily scheduled runs.
- Recovery after an actual scheduled ingestion failure.
- Automatic retries.

The scheduler's startup, job registration, dry-run execution and logging have been verified. Successful live scheduled execution is not claimed.

## 9. Operational instructions

Activate the project virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies if required:

```powershell
python -m pip install -r requirements.txt
```

Run a safe dry-run test:

```powershell
python .\scripts\bronze\run_scheduled_ingestion.py --test
```

Start the normal scheduler:

```powershell
python .\scripts\bronze\run_scheduled_ingestion.py
```

The normal scheduler waits for the next scheduled time and invokes the loader with `--load`. This performs a live BigQuery ingestion. Do not start it unless a live load is intended and approved.

Stop the scheduler with `Ctrl + C`.

## 10. Design decision

APScheduler was selected as a lightweight Python scheduling solution. It demonstrates how the existing ingestion process can be scheduled multiple times per day without introducing additional orchestration infrastructure such as Apache Airflow.

The scheduling mechanism is separate from the ingestion logic, making the implementation easier to maintain and extend.

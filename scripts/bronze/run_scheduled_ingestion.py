import argparse
import logging
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger


# Project configuration
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INGESTION_SCRIPT = (
    PROJECT_ROOT
    / "scripts"
    / "bronze"
    / "load_bronze_bigquery.py"
)

PYTHON_EXECUTABLE = sys.executable
TIMEZONE = ZoneInfo("Europe/Amsterdam")

LOG_DIRECTORY = PROJECT_ROOT / "logs"
LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIRECTORY / "scheduled_ingestion.log"


# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def run_ingestion(load=True):
    """Execute the existing BigQuery Bronze ingestion script."""

    logger.info("Starting Bronze ingestion process.")

    if not INGESTION_SCRIPT.exists():
        raise FileNotFoundError(
            f"Ingestion script not found: {INGESTION_SCRIPT}"
        )

    command = [
        PYTHON_EXECUTABLE,
        str(INGESTION_SCRIPT),
    ]

    if load:
        command.append("--load")
        logger.info("Execution mode: LIVE INGESTION")
    else:
        logger.info("Execution mode: DRY RUN")

    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

        if result.stdout:
            logger.info("Loader output:\n%s", result.stdout)

        if result.stderr:
            logger.warning("Loader messages:\n%s", result.stderr)

        logger.info("Loader process completed successfully.")

    except subprocess.CalledProcessError as error:
        logger.error("Ingestion failed. Exit code: %s", error.returncode)
        logger.error("Output: %s", error.stdout)
        logger.error("Error: %s", error.stderr)
        raise


def main():
    """Run a one-time dry run or start the daily ingestion scheduler."""

    parser = argparse.ArgumentParser(
        description="Schedule Amazon Reviews Bronze ingestion."
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run one dry-run test without modifying BigQuery.",
    )

    args = parser.parse_args()

    if args.test:
        logger.info("Starting one-time scheduler test.")
        run_ingestion(load=False)
        logger.info("Dry-run test completed successfully.")
        return

    scheduler = BlockingScheduler(timezone=TIMEZONE)

    scheduler.add_job(
        run_ingestion,
        trigger=CronTrigger(
            hour="6,12,18",
            minute=0,
            timezone=TIMEZONE,
        ),
        id="amazon_reviews_bronze_ingestion",
        name="Amazon Reviews Bronze Ingestion",
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600,
    )

    logger.info("Amazon Reviews scheduler started.")
    logger.info("Scheduled times: 06:00, 12:00 and 18:00.")
    logger.info("Timezone: Europe/Amsterdam.")
    logger.info("The scheduler will wait for the next scheduled run.")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()

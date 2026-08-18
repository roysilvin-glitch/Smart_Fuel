"""
Daily ETL scheduler using APScheduler.

Runs the data ingestion pipeline daily at 06:00 IST (after OMC price
revisions). Logs alert-level entries on failure and fires a configurable
webhook alert hook.
"""

import logging
import httpx
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings

logger = logging.getLogger(__name__)


def _send_alert(message: str, details: dict | None = None):
    """
    Fire an alert via configured webhook (Slack/Discord/generic).

    Set ALERT_WEBHOOK_URL in env to enable. Expects a URL that accepts
    a JSON POST with {"text": "...", "details": {...}}.
    """
    if not settings.alert_webhook_url:
        logger.info("No ALERT_WEBHOOK_URL configured — alert not sent.")
        return

    payload = {"text": f"🚨 SmartFuel Alert: {message}"}
    if details:
        payload["details"] = details

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(settings.alert_webhook_url, json=payload)
            resp.raise_for_status()
            logger.info(f"Alert sent successfully to webhook.")
    except Exception as e:
        logger.error(f"Failed to send alert webhook: {e}")


def run_daily_etl():
    """
    Daily job: fetch real fuel prices from configured sources.

    On success, logs the result. On failure, logs an ALERT-level entry
    and fires the webhook alert hook.
    """
    logger.info("Starting daily ETL job...")
    try:
        from app.services.data_ingestion import run_ingestion

        result = run_ingestion()

        if result.get("status") == "success":
            logger.info(
                f"Daily ETL completed: {result.get('records_inserted', 0)} new records "
                f"from {result.get('source', 'unknown')} in {result.get('duration_ms', 0)}ms."
            )
            # Invalidate cache after successful sync
            try:
                from app.cache import get_cache
                cache = get_cache()
                cache.invalidate_prices()
                logger.info("Price cache invalidated after successful sync.")
            except ImportError:
                pass  # Cache module not yet available
            except Exception as e:
                logger.warning(f"Cache invalidation failed (non-fatal): {e}")
        else:
            error_msg = result.get("error", "Unknown failure")
            logger.error(f"Daily ETL FAILED: {error_msg}")
            _send_alert(
                f"Daily price sync failed",
                details=result,
            )

    except Exception as e:
        logger.critical(f"Daily ETL job crashed: {e}", exc_info=True)
        _send_alert(f"Daily ETL job crashed: {e}")


def start_scheduler():
    """Initialize and start the background scheduler."""
    scheduler = BackgroundScheduler()

    # Run daily at 6:00 AM IST (UTC+5:30) — after OMC price revisions at 6:00 AM
    scheduler.add_job(
        run_daily_etl,
        trigger=CronTrigger(hour=6, minute=0, timezone="Asia/Kolkata"),
        id="daily_price_update",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Background scheduler started. Daily sync scheduled at 06:00 IST.")
    return scheduler


def stop_scheduler(scheduler: BackgroundScheduler):
    """Gracefully shut down the scheduler."""
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Background scheduler stopped.")

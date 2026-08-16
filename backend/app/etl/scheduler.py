"""
Daily ETL scheduler using APScheduler.
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import logging

from app.etl.seed_data import seed_database

logger = logging.getLogger(__name__)


def run_daily_etl():
    """Daily job to fetch new prices (currently just seeds synthetic data)."""
    logger.info("Starting daily ETL job...")
    try:
        # In a real app, this would call an external API or scrape prices
        # For the MVP, we just ensure the DB is seeded
        seed_database()
        logger.info("Daily ETL job completed successfully.")
    except Exception as e:
        logger.error(f"Daily ETL job failed: {e}")


def start_scheduler():
    """Initialize and start the background scheduler."""
    scheduler = BackgroundScheduler()
    
    # Run daily at 6:30 AM (after OMCs update prices at 6:00 AM)
    scheduler.add_job(
        run_daily_etl,
        trigger=CronTrigger(hour=6, minute=30),
        id="daily_price_update",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("Background scheduler started. Next run at 6:30 AM.")

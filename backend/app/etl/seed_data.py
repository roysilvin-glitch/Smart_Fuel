"""
⚠️  DEPRECATED — This file has been replaced.

For real data:   python -m scripts.backfill_historical
For dev testing:  ENV=dev USE_SYNTHETIC_DATA=true python -m app.etl.seed_dev_fixtures

This file is kept only as a redirect. It will refuse to run.
"""

import sys

print("=" * 60)
print("❌ seed_data.py is DEPRECATED")
print("=" * 60)
print()
print("This synthetic data generator has been replaced with:")
print()
print("  📡 Real data:  python -m scripts.backfill_historical")
print("  🧪 Dev data:   ENV=dev USE_SYNTHETIC_DATA=true python -m app.etl.seed_dev_fixtures")
print()
print("See docs/DATA_SOURCES.md for details on the real data pipeline.")
print("=" * 60)
sys.exit(1)

#!/usr/bin/env python3
"""Pull yesterday's ads performance from Meta & Google, calculate ROAS, and send a Slack report.

Usage:
    python ads_performance_report.py              # report for yesterday
    python ads_performance_report.py 2026-02-10   # report for a specific date
"""

from __future__ import annotations

import logging
import sys
from datetime import date, timedelta
from typing import Any

import config
import google_ads_client
import meta_ads_client
import slack_notifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def calculate_roas(campaigns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add an 'roas' key to each campaign dict."""
    for camp in campaigns:
        spend = camp["spend"]
        camp["roas"] = camp["revenue"] / spend if spend > 0 else 0.0
    return campaigns


def fetch_all_campaigns(report_date: date) -> list[dict[str, Any]]:
    """Fetch campaign data from all ad platforms and merge."""
    all_campaigns: list[dict[str, Any]] = []
    errors: list[str] = []

    try:
        meta_data = meta_ads_client.fetch_campaign_data(report_date)
        all_campaigns.extend(meta_data)
    except Exception:
        logger.exception("Failed to fetch Meta Ads data")
        errors.append("Meta Ads")

    try:
        google_data = google_ads_client.fetch_campaign_data(report_date)
        all_campaigns.extend(google_data)
    except Exception:
        logger.exception("Failed to fetch Google Ads data")
        errors.append("Google Ads")

    if errors and not all_campaigns:
        raise RuntimeError(
            f"All data sources failed: {', '.join(errors)}. Cannot generate report."
        )

    if errors:
        logger.warning(
            "Partial failure — missing data from: %s. Reporting with available data.",
            ", ".join(errors),
        )

    return all_campaigns


def run(report_date: date | None = None) -> None:
    if report_date is None:
        report_date = date.today() - timedelta(days=1)

    logger.info("Generating ads performance report for %s", report_date)

    campaigns = fetch_all_campaigns(report_date)
    campaigns = calculate_roas(campaigns)

    # Sort: worst ROAS first so underperformers are prominent
    campaigns.sort(key=lambda c: c["roas"])

    logger.info(
        "Sending Slack report — %d campaigns, threshold %.1fx",
        len(campaigns),
        config.ROAS_THRESHOLD,
    )
    slack_notifier.send_report(campaigns, report_date, config.ROAS_THRESHOLD)
    logger.info("Done.")


def main() -> None:
    report_date = None
    if len(sys.argv) > 1:
        try:
            report_date = date.fromisoformat(sys.argv[1])
        except ValueError:
            print(f"Invalid date format: {sys.argv[1]}. Use YYYY-MM-DD.", file=sys.stderr)
            sys.exit(1)
    run(report_date)


if __name__ == "__main__":
    main()

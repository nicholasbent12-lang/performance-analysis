"""Fetch yesterday's campaign performance data from Meta (Facebook) Ads API."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.api import FacebookAdsApi

import config

logger = logging.getLogger(__name__)


def _init_api() -> None:
    FacebookAdsApi.init(
        app_id=config.META_APP_ID,
        app_secret=config.META_APP_SECRET,
        access_token=config.META_ACCESS_TOKEN,
    )


def fetch_campaign_data(report_date: date | None = None) -> list[dict[str, Any]]:
    """Return a list of campaign dicts with keys: campaign_name, spend, revenue, source."""
    _init_api()

    if report_date is None:
        report_date = date.today() - timedelta(days=1)

    date_str = report_date.isoformat()
    account = AdAccount(config.META_AD_ACCOUNT_ID)

    params = {
        "time_range": {"since": date_str, "until": date_str},
        "level": "campaign",
        "filtering": [
            {"field": "spend", "operator": "GREATER_THAN", "value": "0"}
        ],
    }
    fields = [
        "campaign_name",
        "spend",
        "action_values",
        "actions",
    ]

    logger.info("Fetching Meta Ads data for %s", date_str)
    insights = account.get_insights(params=params, fields=fields)

    campaigns: list[dict[str, Any]] = []
    for row in insights:
        spend = float(row.get("spend", 0))
        revenue = _extract_purchase_revenue(row)
        campaigns.append(
            {
                "campaign_name": row["campaign_name"],
                "spend": spend,
                "revenue": revenue,
                "source": "meta",
            }
        )

    logger.info("Retrieved %d Meta campaigns", len(campaigns))
    return campaigns


def _extract_purchase_revenue(row: dict) -> float:
    """Extract purchase/conversion revenue from action_values."""
    action_values = row.get("action_values", [])
    if not action_values:
        return 0.0

    purchase_types = {"offsite_conversion.fb_pixel_purchase", "purchase", "omni_purchase"}
    for action in action_values:
        if action.get("action_type") in purchase_types:
            return float(action.get("value", 0))
    return 0.0

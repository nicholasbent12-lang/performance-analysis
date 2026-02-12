"""Fetch yesterday's campaign performance data from Google Ads API."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from google.ads.googleads.client import GoogleAdsClient

import config

logger = logging.getLogger(__name__)


def _build_client() -> GoogleAdsClient:
    return GoogleAdsClient.load_from_dict(
        {
            "developer_token": config.GOOGLE_ADS_DEVELOPER_TOKEN,
            "client_id": config.GOOGLE_ADS_CLIENT_ID,
            "client_secret": config.GOOGLE_ADS_CLIENT_SECRET,
            "refresh_token": config.GOOGLE_ADS_REFRESH_TOKEN,
            "login_customer_id": config.GOOGLE_ADS_LOGIN_CUSTOMER_ID,
            "use_proto_plus": True,
        }
    )


def fetch_campaign_data(report_date: date | None = None) -> list[dict[str, Any]]:
    """Return a list of campaign dicts with keys: campaign_name, spend, revenue, source."""
    client = _build_client()
    ga_service = client.get_service("GoogleAdsService")

    if report_date is None:
        report_date = date.today() - timedelta(days=1)

    date_str = report_date.strftime("%Y-%m-%d")

    query = f"""
        SELECT
            campaign.name,
            metrics.cost_micros,
            metrics.conversions_value
        FROM campaign
        WHERE segments.date = '{date_str}'
          AND metrics.cost_micros > 0
        ORDER BY metrics.cost_micros DESC
    """

    logger.info("Fetching Google Ads data for %s", date_str)
    response = ga_service.search_stream(
        customer_id=config.GOOGLE_ADS_CUSTOMER_ID, query=query
    )

    campaigns: list[dict[str, Any]] = []
    for batch in response:
        for row in batch.results:
            spend = row.metrics.cost_micros / 1_000_000
            revenue = row.metrics.conversions_value
            campaigns.append(
                {
                    "campaign_name": row.campaign.name,
                    "spend": spend,
                    "revenue": revenue,
                    "source": "google",
                }
            )

    logger.info("Retrieved %d Google campaigns", len(campaigns))
    return campaigns

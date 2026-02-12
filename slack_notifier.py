"""Send a formatted Slack message with campaign ROAS performance."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

import config

logger = logging.getLogger(__name__)

SOURCE_LABELS = {"meta": "Meta", "google": "Google"}


def send_report(
    campaigns: list[dict[str, Any]],
    report_date: date,
    roas_threshold: float,
) -> None:
    """Post a performance report to Slack.

    Each campaign dict must contain: campaign_name, spend, revenue, roas, source.
    Underperforming campaigns (ROAS < threshold) are shown with a red attachment bar.
    """
    client = WebClient(token=config.SLACK_BOT_TOKEN)
    channel = config.SLACK_CHANNEL

    if not campaigns:
        client.chat_postMessage(
            channel=channel,
            text=f"No active campaigns with spend found for {report_date}.",
        )
        return

    underperforming = [c for c in campaigns if c["roas"] < roas_threshold]
    performing = [c for c in campaigns if c["roas"] >= roas_threshold]

    total_spend = sum(c["spend"] for c in campaigns)
    total_revenue = sum(c["revenue"] for c in campaigns)
    overall_roas = total_revenue / total_spend if total_spend else 0.0

    # -- Build Slack blocks (header + summary) --
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"Ads Performance Report — {report_date}",
            },
        },
        {
            "type": "section",
            "fields": [
                _md(f"*Total Spend:*\n${total_spend:,.2f}"),
                _md(f"*Total Revenue:*\n${total_revenue:,.2f}"),
                _md(f"*Overall ROAS:*\n{overall_roas:.2f}x"),
                _md(f"*Campaigns:*\n{len(campaigns)}"),
            ],
        },
        {"type": "divider"},
    ]

    if underperforming:
        blocks.append(
            {
                "type": "section",
                "text": _md(
                    f":red_circle: *{len(underperforming)} Underperforming Campaign{'s' if len(underperforming) != 1 else ''}* (ROAS < {roas_threshold}x)"
                ),
            }
        )

    if performing:
        blocks.append(
            {
                "type": "section",
                "text": _md(
                    f":large_green_circle: *{len(performing)} On-Target Campaign{'s' if len(performing) != 1 else ''}* (ROAS >= {roas_threshold}x)"
                ),
            }
        )

    # -- Build attachments: red for underperforming, green for performing --
    attachments = []

    for camp in sorted(underperforming, key=lambda c: c["roas"]):
        attachments.append(_campaign_attachment(camp, color="#e01e5a"))

    for camp in sorted(performing, key=lambda c: c["roas"], reverse=True):
        attachments.append(_campaign_attachment(camp, color="#2eb67d"))

    # Slack limits 50 attachments per message; truncate if needed
    if len(attachments) > 50:
        attachments = attachments[:50]
        blocks.append(
            {
                "type": "context",
                "elements": [_md("_Showing top 50 campaigns. Full data available in the dashboard._")],
            }
        )

    fallback_text = (
        f"Ads Performance Report — {report_date} | "
        f"ROAS: {overall_roas:.2f}x | "
        f"Spend: ${total_spend:,.2f} | "
        f"Revenue: ${total_revenue:,.2f}"
    )

    try:
        client.chat_postMessage(
            channel=channel,
            text=fallback_text,
            blocks=blocks,
            attachments=attachments,
        )
        logger.info("Slack report sent to %s", channel)
    except SlackApiError as exc:
        logger.error("Failed to send Slack message: %s", exc.response["error"])
        raise


def _campaign_attachment(camp: dict[str, Any], color: str) -> dict:
    source_label = SOURCE_LABELS.get(camp["source"], camp["source"])
    return {
        "color": color,
        "blocks": [
            {
                "type": "section",
                "fields": [
                    _md(f"*{camp['campaign_name']}*\n_{source_label}_"),
                    _md(
                        f"Spend: ${camp['spend']:,.2f}  |  "
                        f"Rev: ${camp['revenue']:,.2f}  |  "
                        f"ROAS: *{camp['roas']:.2f}x*"
                    ),
                ],
            }
        ],
    }


def _md(text: str) -> dict:
    return {"type": "mrkdwn", "text": text}

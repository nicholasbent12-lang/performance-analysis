import os
from dotenv import load_dotenv

load_dotenv()


def _require(var: str) -> str:
    val = os.environ.get(var)
    if not val:
        raise EnvironmentError(f"Missing required environment variable: {var}")
    return val


# Meta Ads
META_APP_ID = _require("META_APP_ID")
META_APP_SECRET = _require("META_APP_SECRET")
META_ACCESS_TOKEN = _require("META_ACCESS_TOKEN")
META_AD_ACCOUNT_ID = _require("META_AD_ACCOUNT_ID")

# Google Ads
GOOGLE_ADS_DEVELOPER_TOKEN = _require("GOOGLE_ADS_DEVELOPER_TOKEN")
GOOGLE_ADS_CLIENT_ID = _require("GOOGLE_ADS_CLIENT_ID")
GOOGLE_ADS_CLIENT_SECRET = _require("GOOGLE_ADS_CLIENT_SECRET")
GOOGLE_ADS_REFRESH_TOKEN = _require("GOOGLE_ADS_REFRESH_TOKEN")
GOOGLE_ADS_LOGIN_CUSTOMER_ID = _require("GOOGLE_ADS_LOGIN_CUSTOMER_ID")
GOOGLE_ADS_CUSTOMER_ID = _require("GOOGLE_ADS_CUSTOMER_ID")

# Slack
SLACK_BOT_TOKEN = _require("SLACK_BOT_TOKEN")
SLACK_CHANNEL = os.environ.get("SLACK_CHANNEL", "#ads-performance")

# Analysis
ROAS_THRESHOLD = float(os.environ.get("ROAS_THRESHOLD", "2.0"))

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import aiohttp
import pycountry
from aiohttp import ClientTimeout
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

from utils.logger import get_custom_logger

logger = get_custom_logger()

ROOT_DIR = Path(__file__).resolve().parents[1]
TARGET_JSON = ROOT_DIR / "cheapest_farm_region.json"
STEAM_ASSETS_URL = "https://steamassets.com/"
RATES_URL = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/inr.json"

# Minimal curated mapping of historical farm region currencies to ISO2 codes.
# Extend this as new regions emerge (e.g., when a cheaper country is discovered).
# Format: currency_code -> ISO2_country_code
CURRENCY_TO_COUNTRY = {
    "RUB": "RU",  # Russia
    "IDR": "ID",  # Indonesia
    "INR": "IN",  # India
}


def _get_country_code_for_currency(currency_code: str) -> str | None:
    """
    Resolve ISO2 country code for a given currency code using pycountry.
    
    First checks the curated mapping, then optionally uses pycountry for
    validation and fallback lookup.
    
    Args:
        currency_code: 3-letter ISO 4217 currency code (e.g., "RUB", "IDR")
    
    Returns:
        ISO2 country code (e.g., "RU") or None if unmappable.
    """
    # Check curated mapping first
    if currency_code in CURRENCY_TO_COUNTRY:
        return CURRENCY_TO_COUNTRY[currency_code]
    
    # Validate the currency exists in pycountry
    try:
        currency = pycountry.currencies.get(alpha_3=currency_code)
        if not currency:
            logger.warning(
                f"Currency {currency_code} not found in pycountry. "
                f"Add to CURRENCY_TO_COUNTRY mapping if it becomes cheapest."
            )
            return None
    except Exception as e:
        logger.debug(f"Error validating currency {currency_code}: {e}")
        return None
    
    # At this point, currency is valid but unmapped.
    # Log so user can add it when it becomes a viable farm region.
    logger.warning(
        f"New farm currency detected: {currency_code}. "
        f"Add mapping in farm_region_updater.py CURRENCY_TO_COUNTRY to use this region."
    )
    return None


async def _fetch_prices() -> list[str]:
    ua = UserAgent()
    headers = {"User-Agent": ua.chrome}

    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            timeout = ClientTimeout(total=30)
            async with session.get(STEAM_ASSETS_URL, timeout=timeout) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch SteamAssets data: status={response.status}")
                    return []

                html = await response.text()
                soup = BeautifulSoup(html, "html.parser")
                target_divs = []
                for div in soup.select("body > main > div"):
                    header = div.find("h2")
                    if header and "Armory Pass" in header.text:
                        target_divs = div.select("div.list-prices > div")
                        break

                prices: list[str] = []
                for div in target_divs:
                    for span in div.find_all("span"):
                        prices.append(span.text.strip())
                return prices
    except aiohttp.ClientError as e:
        logger.error(f"Client error while fetching SteamAssets data: {e}")
        return []
    except asyncio.TimeoutError:
        logger.error("Timed out while fetching SteamAssets data")
        return []
    except Exception as e:
        logger.exception(f"Unexpected error while fetching SteamAssets data: {e}")
        return []


async def _get_currency_rates() -> dict[str, float]:
    async with aiohttp.ClientSession() as session:
        async with session.get(RATES_URL, timeout=ClientTimeout(total=30)) as response:
            data: dict[str, Any] = await response.json()
            return data.get("inr", {})


async def _resolve_cheapest_country() -> str | None:
    raw_prices = await _fetch_prices()
    if not raw_prices:
        return None

    prices_data: dict[str, float] = {}
    for price_str in raw_prices:
        match = re.search(r"([A-Z]{3}): ([\d\.]+)", price_str)
        if match:
            currency = match.group(1)
            price = float(match.group(2))
            prices_data[currency] = price

    if not prices_data:
        return None

    rates = await _get_currency_rates()
    normalized_prices: list[dict[str, float | str]] = []

    for currency, price in prices_data.items():
        if currency == "INR":
            inr_price = price
        else:
            key = currency.lower()
            if key not in rates:
                logger.debug(f"Skipping {currency}: missing rate")
                continue
            inr_price = price / rates[key]

        normalized_prices.append(
            {
                "currency": currency,
                "original_price": price,
                "inr_price": inr_price,
            }
        )

    if not normalized_prices:
        return None

    normalized_prices.sort(key=lambda x: float(x["inr_price"]))
    
    # Commented out as it's not needed in account gen.

    #logger.info("Cheapest 5 farm options:")
    #for i, item in enumerate(normalized_prices[:5], start=1):
    #    logger.info(
    #        f"{i}. {item['currency']}: {item['original_price']} -> INR {float(item['inr_price']):.2f}"
    #    )

    best_currency = str(normalized_prices[0]["currency"])
    best_country = _get_country_code_for_currency(best_currency)
    if not best_country:
        logger.error(
            f"No ISO2 country mapping for cheapest currency {best_currency}. "
            f"Cannot update farm region. Add {best_currency} -> ISO2_CODE to CURRENCY_TO_COUNTRY."
        )
        return None

    return best_country


def _load_existing_country() -> str | None:
    try:
        if not TARGET_JSON.exists():
            return None
        payload = json.loads(TARGET_JSON.read_text(encoding="utf-8"))
        country = payload.get("country")
        return str(country).strip() if country else None
    except Exception as e:
        logger.warning(f"Failed reading existing farm region json: {e}")
        return None


def _write_region_json(country: str) -> None:
    payload = {
        "country": country,
        "last_updated": datetime.now().isoformat(timespec="seconds"),
    }
    TARGET_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def update_cheapest_farm_region() -> bool:
    """Update cheapest_farm_region.json and log critical if country changes.

    Returns True when the updater completes successfully (even if no change),
    False when it cannot determine a cheapest region.
    """
    try:
        cheapest_country = asyncio.run(_resolve_cheapest_country())
    except Exception as e:
        logger.exception(f"Failed to resolve cheapest farm region: {e}")
        return False

    if not cheapest_country:
        logger.warning("Could not determine cheapest farm region; keeping current json")
        return False

    old_country = _load_existing_country()
    _write_region_json(cheapest_country)

    if old_country and old_country != cheapest_country:
        logger.critical(
            f"Farm region changed: {old_country} -> {cheapest_country}. cheapest_farm_region.json updated."
        )
    else:
        logger.info(f"Farm region set to {cheapest_country}. cheapest_farm_region.json updated.")

    return True

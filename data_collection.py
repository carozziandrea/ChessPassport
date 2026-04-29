import logging

from functools import lru_cache

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class ScraperError(Exception):
    """Raised when the scraper fails to retrieve data."""


@lru_cache(maxsize=128)
def countries_list(username: str) -> list[str]:
    """
    Fetch the list of passport countries for a given Chess.com username.
    Uses Playwright to render the page and click the Passports tab.
    """
    html_content = ""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            try:
                page.goto(f"https://www.chess.com/member/{username}/awards")
                
                # Wait for the "Passports" tab and click it
                # Using a robust selector for the tab
                tab_locator = page.locator("a", has_text="Passports")
                tab_locator.wait_for(state="visible", timeout=10000)
                tab_locator.click()

                # Wait for the passport items to load.
                # "award-item-name" is the class of the passport title.
                page.locator(".award-item-name").first.wait_for(state="visible", timeout=10000)

                html_content = page.content()

            except PlaywrightTimeoutError as e:
                logger.error("Timeout loading passport data for '%s': %s", username, e)
                raise ScraperError(f"Could not find passport data for user '{username}'. Check that the username exists and has passport awards.") from e
            except Exception as e:
                logger.error("Browser error while scraping '%s': %s", username, e)
                raise ScraperError(f"Browser error while loading data for '{username}'.") from e
            finally:
                browser.close()

    except ScraperError:
        raise
    except Exception as e:
        logger.error("Failed to start Playwright: %s", e)
        raise ScraperError("Could not start the browser. Make sure you ran 'playwright install chromium'.") from e

    soup = BeautifulSoup(html_content, 'html.parser')
    divs = soup.find_all('div', class_='award-item-img-container')

    countries = []
    for d in divs:
        has_image = d.find('img')
        if has_image:
            countries.append(has_image.get('alt'))

    return countries

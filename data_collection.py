import logging

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class ScraperError(Exception):
    """Raised when the scraper fails to retrieve data."""


def countries_list(username):
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--disable-images")

    try:
        driver = webdriver.Chrome(options=chrome_options)
    except WebDriverException as e:
        logger.error("Failed to start Chrome: %s", e)
        raise ScraperError("Could not start the browser. Is Chrome/ChromeDriver installed?") from e

    try:
        driver.get(f"https://www.chess.com/member/{username}/awards")

        wait = WebDriverWait(driver, 10)

        element = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Passports')]"))
        )
        element.click()

        wait.until(
            EC.visibility_of_element_located((By.CLASS_NAME, "award-item-name"))
        )

        html_content = driver.page_source

    except TimeoutException as e:
        logger.error("Timeout loading passport data for '%s': %s", username, e)
        raise ScraperError(f"Could not find passport data for user '{username}'. Check that the username exists and has passport awards.") from e
    except NoSuchElementException as e:
        logger.error("Page structure changed or element not found for '%s': %s", username, e)
        raise ScraperError("Unexpected page structure. The Chess.com page layout may have changed.") from e
    except WebDriverException as e:
        logger.error("Browser error while scraping '%s': %s", username, e)
        raise ScraperError(f"Browser error while loading data for '{username}'.") from e
    finally:
        driver.quit()

    soup = BeautifulSoup(html_content, 'html.parser')
    divs = soup.find_all('div', class_='award-item-img-container')

    countries = []
    for d in divs:
        has_image = d.find('img')
        if has_image:
            countries.append(has_image.get('alt'))

    return countries

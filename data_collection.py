from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

def countries_list(username):

    # Setup Chrome to stay open after script runs (optional, for debugging)
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--disable-images")  # Optional: faster loading
    chrome_options.add_experimental_option("detach", True)

    driver = webdriver.Chrome(options=chrome_options)

    driver.get(f"https://www.chess.com/member/{username}/awards")

    wait = WebDriverWait(driver, 10)

    # Click the dropdown button to open options
    element = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Passports')]"))
    )
    element.click()

    wait.until(
        EC.visibility_of_element_located((By.CLASS_NAME, "award-item-name"))
    )

    html_content = driver.page_source

    driver.quit()

    with open("output.html", "w", encoding="utf-8") as file:
        file.write(html_content)


    soup = BeautifulSoup(html_content, 'html.parser')
    divs = soup.find_all('div', class_='award-item-img-container')

    countries = []
    for d in divs:
        has_image = d.find('img')
        if has_image:
            countries.append(has_image.get('alt'))

    return countries

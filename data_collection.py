from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import geopandas as gpd

def countries_list():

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

    driver.get("https://www.chess.com/member/tanderix/awards")
    #driver.maximize_window()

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
    span = soup.select('span', class_='award-item-name')

    divs = soup.find_all('div', class_='award-item-img-container')

    count = 0
    countries = []
    for d in divs:
        has_image = d.find('img')
        if has_image:
            count += 1
            countries.append(has_image.get('alt'))

    print(count)

    # Ottieni solo il testo contenuto
    for ele in span:
        testo = ele.text.strip()
        #print(f'Testo: {testo}')

    return countries



# Close the browser if you want
# driver.quit()

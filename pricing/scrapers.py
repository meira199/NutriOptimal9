from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

import urllib.parse
import re
import time
import os



def create_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    remote_url = os.environ.get("REMOTE_CHROME_URL")

    print("🧪 DEBUG REMOTE_CHROME_URL =", remote_url, flush=True)

    if not remote_url:
        raise Exception("REMOTE_CHROME_URL not set")

    driver = webdriver.Remote(
        command_executor=remote_url,
        options=chrome_options
    )
    return driver




def get_prices_shufersal(products):
    print("[SCRAPER] Shufersal start")
    driver = create_driver()
    wait = WebDriverWait(driver, 15)
    price_per_gram_list = []

    try:
        def convert_to_per_gram(price_text):
            if not price_text:
                return 0
            try:
                price = float(price_text.split()[0])
            except:
                return 0

            if "1 ק" in price_text or "יחידה" in price_text:
                return price / 1000
            if "100" in price_text:
                return price / 100
            return price / 1000

        def extract_price(item):
            try:
                extra = item.find_element(By.CSS_SELECTOR, "div.smallText.pricePerUnit")
                return extra.text.strip(), False
            except:
                pass

            try:
                number = item.find_element(By.CSS_SELECTOR, "span.number").text.strip()
                unit = item.find_element(By.CSS_SELECTOR, "span.priceUnit").text.strip()
                return f"{number} {unit}", "יח" in unit
            except:
                return None, None

        for product in products:
            url = f"https://www.shufersal.co.il/online/he/search?text={urllib.parse.quote(product)}"
            driver.get(url)
            time.sleep(2)

            try:
                items = wait.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "li[data-product-code]"))
                )
            except:
                price_per_gram_list.append(0)
                continue

            if not items:
                price_per_gram_list.append(0)
                continue

            price_text, _ = extract_price(items[0])
            price_per_gram_list.append(round(convert_to_per_gram(price_text), 4))
        print("[SCRAPER] Shufersal done")
        return price_per_gram_list

    finally:
        driver.quit()



def get_prices_victory(products):
    print("[SCRAPER] victory start")
    driver = create_driver()
    wait = WebDriverWait(driver, 15)
    prices = []

    try:
        def extract_number(text):
            m = re.search(r"([\d.]+)", text)
            return float(m.group(1)) if m else None

        def convert_to_per_gram(price_text):
            if not price_text:
                return 0

            price = extract_number(price_text)
            if price is None:
                return 0

            if "ק\"ג" in price_text or "יחידה" in price_text:
                return price / 1000

            if "100" in price_text:
                return price / 100

            return 0

        def extract_price(item):
            try:
                text = item.find_element(By.CSS_SELECTOR, "span.price").text.strip()
                if "ק\"ג" in text or extract_number(text):
                    return text
            except:
                pass

            try:
                text = item.find_element(By.CSS_SELECTOR, "span.normalize-price").text.strip()
                if "100" in text:
                    return text
            except:
                pass

            return None

        for product in products:
            url = f"https://www.victoryonline.co.il/search/{urllib.parse.quote(product)}"
            driver.get(url)
            time.sleep(2)

            try:
                items = wait.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div.product"))
                )
            except:
                prices.append(0)
                continue

            found = None
            for item in items:
                price_text = extract_price(item)
                if price_text:
                    found = price_text
                    break

            prices.append(round(convert_to_per_gram(found), 4) if found else 0)
        print("[SCRAPER] victory done")
        return prices

    finally:
        driver.quit()



def get_prices_from_rami_levy(products):
    print("[SCRAPER] rami_levy start")
    driver = create_driver()
    wait = WebDriverWait(driver, 25)
    prices = []

    try:
        def extract_regular_price(card):
            text = card.text.replace("₪", " ").replace(",", ".")
            m = re.search(r"\d+\.\d{1,2}", text)
            return float(m.group()) if m else None

        def extract_price_100g(card):
            try:
                span = card.find_element(
                    By.CSS_SELECTOR, "span.gray-dark.xs-text.font-weight-light"
                )
                text = span.text.replace("₪", "").replace(",", ".")
                m = re.search(r"\d+\.\d{1,2}", text)
                return float(m.group()) if m else None
            except:
                return None

        def get_unit_type(card):
            try:
                spans = card.find_elements(By.CSS_SELECTOR, "span.xs-text")
                for s in spans:
                    if "ק\"ג" in s.text:
                        return "kg"
                    if "יח" in s.text:
                        return "unit"
            except:
                pass
            return None

        for product in products:
            url = f"https://www.rami-levy.co.il/he/online/search?q={urllib.parse.quote(product)}"
            driver.get(url)
            time.sleep(2)

            try:
                items = wait.until(
                    EC.presence_of_all_elements_located(
                        (By.CSS_SELECTOR, "div.product-flex")
                    )
                )
            except:
                prices.append(0)
                continue

            if not items:
                prices.append(0)
                continue

            card = items[0]
            unit_type = get_unit_type(card)

            if unit_type == "unit":
                p100 = extract_price_100g(card)
                if p100 is not None:
                    prices.append(round(p100 / 100, 4))
                else:
                    pr = extract_regular_price(card)
                    prices.append(round(pr / 1000, 4) if pr else 0)
            else:
                pr = extract_regular_price(card)
                prices.append(round(pr / 1000, 4) if pr else 0)
        print("[SCRAPER] rami_levy done")
        return prices

    finally:
        driver.quit()

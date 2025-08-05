from selenium import webdriver  # pip install selenium
from selenium.webdriver.chrome.options import Options
from notifypy import Notify
from bs4 import BeautifulSoup
from datetime import datetime
from pymongo import MongoClient

#pip install beautifulsoup4

client = MongoClient("mongodb://localhost:27017/")
db = client["amazon"]
collection = db["prices"]

import os

import re



def notify():
    notification = Notify()
    notification.title = "Extracting Data"
    notification.message = "Extracting data from Amazon"
    notification.send() 

def extract_asin_from_url(url):
    match = re.search(r"/dp/([A-Z0-9]{10})", url)
    return match.group(1) if match else None

def get_data():
    options = Options()
    options.add_argument("--headless")
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    options.add_argument(f"user-agent={user_agent}")

    driver = webdriver.Chrome(options=options)

    if not os.path.exists("data"):
        os.makedirs("data")

    with open("products.txt") as f:
        products = f.readlines()

    for product in products:
        product = product.strip()
        if not product:
            continue

        # Extract ASIN from URL or use it directly if it's already an ASIN
        asin = extract_asin_from_url(product) if "amazon." in product else product
        if not asin:
            print(f"❌ Could not extract ASIN from: {product}")
            continue

        url = f"https://www.amazon.in/dp/{asin}"
        driver.get(url)

        page_source = driver.page_source
        with open(f"data/{asin}.html", "w", encoding="utf-8") as f:
            f.write(page_source)

        print(f"✅ Saved page for ASIN: {asin}")

    driver.quit()





def extract_data():
    files = os.listdir("data")
    
    with open("finaldata.txt", "w", encoding="utf-8") as f_out:
        for file in files:
            print(f"\n{file}")
            with open(f"data/{file}", encoding="utf-8") as f:
                content = f.read()

            soup = BeautifulSoup(content, 'html.parser')
            time_now = datetime.now()

            # --- Extract product title ---
            title_tag = soup.find(id="productTitle")
            if title_tag:
                title = title_tag.get_text(strip=True)
                print("Product:", title)
            else:
                title = "Product title not found"
                print(title)

            # --- Extract product price ---
            price = "Price not found"
            price_container = soup.find("span", class_="a-price")
            if price_container:
                whole = price_container.find("span", class_="a-price-whole")
                decimal = price_container.find("span", class_="a-price-fraction")
                if whole:
                    price = whole.get_text(strip=True).replace(",", "")
                    if decimal:
                        price += decimal.get_text(strip=True)
                    print("Price:", price)

            # Fallback: check a-offscreen
            if price == "Price not found":
                alt_price = soup.find("span", class_="a-offscreen")
                if alt_price:
                    price = alt_price.get_text(strip=True).replace("₹", "").replace(",", "")
                    print("Price:", price)
                else:
                    print("Price not found.")

            # --- Extract ASIN ---
            asin = "ASIN not found"

            # 1. Common tables
            table = soup.find("table", {"id": "productDetails_techSpec_section_1"}) or \
                    soup.find("table", {"id": "productDetails_detailBullets_sections1"}) or \
                    soup.find("table", class_="prodDetAttrValue")

            if table:
                rows = table.find_all("tr")
                for row in rows:
                    header = row.find("th")
                    data = row.find("td")
                    if header and data and "ASIN" in header.get_text(strip=True):
                        asin = data.get_text(strip=True)
                        break

            # 2. Detail bullets
            if asin == "ASIN not found":
                bullets = soup.select("#detailBullets_feature_div li")
                for item in bullets:
                    spans = item.find_all("span")
                    if len(spans) >= 2:
                        label = spans[0].get_text(strip=True)
                        value = spans[1].get_text(strip=True)
                        if "ASIN" in label:
                            asin = value
                            break

            # 3. Meta tag
            if asin == "ASIN not found":
                meta_asin = soup.find("meta", {"name": "ASIN"})
                if meta_asin and meta_asin.get("content"):
                    asin = meta_asin["content"]

            # 4. Regex from page URL content
            if asin == "ASIN not found":
                match = re.search(r'/dp/([A-Z0-9]{10})', content)
                if match:
                    asin = match.group(1)

            # 5. Fallback from filename
            if asin == "ASIN not found":
                asin = file.replace(".html", "")

            print("ASIN:", asin)

            # --- Write cleaned data to file ---
            f_out.write(f"{title}~~{price}~~{asin}~~{time_now}\n")
            # Convert price string to int
            try:
                priceInt = int(float(price))  # "5999.00" -> 5999
            except:
                print(f"❌ Failed to convert price '{price}' to int")
                priceInt = -1  # Or handle error

            collection.insert_one({"priceInt": priceInt, "asin": asin, "title": title, "time": time_now})
            print(f"✅ Inserted into MongoDB: {asin}, ₹{priceInt}")



if __name__ == "__main__":
    
    # notify()
    get_data()
    extract_data()  

      


    





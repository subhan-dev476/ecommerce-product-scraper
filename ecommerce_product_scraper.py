from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
from datetime import datetime
import csv
import logging

logging.basicConfig(
    filename="error.log",
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

filename = f"Product_Data_{datetime.now().strftime('%y_%m_%d')}.csv"


def get_products(page):
    all_products = []

    rating_map = {
        "One": 1,
        "Two": 2,
        "Three": 3,
        "Four": 4,
        "Five": 5
    }

    while True:
        page.wait_for_selector(".product_pod")
        books = page.query_selector_all(".product_pod")

        for b in books:
            try:
    
                title_tag = b.query_selector("h3 a")
                title = title_tag.get_attribute("title").strip()
                href = title_tag.get_attribute("href")
                product_link = urljoin(page.url, href)

    
                price_tag = b.query_selector(".price_color")
                raw_price = price_tag.inner_text()
                price = float(
                    raw_price.replace("£", "")
                    .replace("Â£", "")
                    .replace(",", "")
                    .strip()
                )


                rating_tag = b.query_selector(".star-rating")
                classes = rating_tag.get_attribute("class").split()
                rating = rating_map.get(classes[1], 0)

                all_products.append({
                    "Title": title,
                    "Price": price,
                    "Rating": rating,
                    "Product Link": product_link
                })

            except Exception as e:
                logging.error(f"Error in listing: {e}")
                continue

        next_btn = page.query_selector(".next a")
        if next_btn:
            old_url = page.url
            with page.expect_navigation():
                next_btn.click()

            page.wait_for_function(f"window.location.href !== '{old_url}'")
        else:
            break

    return all_products


def get_details(browser, products):
    page = browser.new_page()

    for p in products:
        try:
            page.goto(p["Product Link"])
            page.wait_for_selector(".product_main")


            desc = "Not Available"
            desc_tag = page.query_selector(".product_description + p")
            if desc_tag:
                desc = desc_tag.inner_text().strip()


            category = "Not Available"
            cat_tags = page.query_selector_all(".breadcrumb li")
            if cat_tags and len(cat_tags) >= 3:
                category = cat_tags[2].inner_text().strip()


            stock = "Not Available"
            stock_tag = page.query_selector(".instock.availability")
            if stock_tag:
                stock = stock_tag.inner_text().strip()


            p["Category"] = category
            p["Stock"] = stock
            p["Description"] = desc

        except Exception as e:
            logging.error(f"Error on detail page {p['Product Link']}: {e}")
            p["Category"] = "Error"
            p["Stock"] = "Error"
            p["Description"] = "Error"

    page.close()
    return products


def save_csv(data):
    if not data:
        print("No data found")
        return

    headers = data[0].keys()

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(data)


def main():
    base_url = "http://books.toscrape.com/"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, channel="chrome")
        page = browser.new_page()

        page.goto(base_url)

        print("Scraping listing...")
        products = get_products(page)
        print(f"{len(products)} products scraped")

        print("Scraping details...")
        products = get_details(browser, products)

        save_csv(products)

        print(f"Saved {len(products)} products to CSV")

        browser.close()


if __name__ == "__main__":
    main()
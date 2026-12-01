#!/usr/bin/env python3
"""Optional Selenium browser scraper for directory pages rendered dynamically."""
import argparse
import csv
import re
import sys
import time
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

DEFAULT_URL = "https://web.archive.org/web/20250708180027/https://www.myfootdr.com.au/our-clinics/"
FIELDS = ["Name of Clinic", "Address", "Email", "Phone", "Services"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")
    row = dict.fromkeys(FIELDS, "")
    h1 = soup.find("h1")
    row["Name of Clinic"] = h1.get_text(" ", strip=True) if h1 else ""
    address = soup.find(attrs={"itemprop": "address"}) or soup.select_one(".address, [class*='address']")
    row["Address"] = address.get_text(" ", strip=True) if address else ""
    mail = soup.select_one("a[href^='mailto:']")
    if mail:
        row["Email"] = EMAIL_RE.search(mail.get("href", "")).group(0) if EMAIL_RE.search(mail.get("href", "")) else ""
    if not row["Email"]:
        m = EMAIL_RE.search(soup.get_text(" ", strip=True))
        row["Email"] = m.group(0) if m else ""
    phone = soup.select_one("a[href^='tel:']")
    row["Phone"] = phone.get("href", "").replace("tel:", "").replace("+61", "0") if phone else ""
    services = [li.get_text(" ", strip=True) for li in soup.select("[class*='service'] li, .services li")]
    row["Services"] = ", ".join(s for s in services[:15] if s)
    return row


def main():
    parser = argparse.ArgumentParser(description="Selenium browser fallback scraper.")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output", default="myfootdr_clinics.csv")
    parser.add_argument("--delay", type=float, default=2.5)
    args = parser.parse_args()
    options = Options()
    options.add_argument("--headless=new")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    rows, urls = [], []
    try:
        driver.get(args.url)
        WebDriverWait(driver, 20).until(lambda d: d.find_elements(By.TAG_NAME, "a"))
        directory_host = urlparse(args.url).netloc
        for a in driver.find_elements(By.TAG_NAME, "a"):
            href = a.get_attribute("href")
            if href and urlparse(href).netloc == directory_host and any(term in href.lower() for term in ("clinic", "podiatry", "podiatrist")):
                if not any(skip in href.lower() for skip in ("our-clinics", "our-services", "about-us")) and href not in urls:
                    urls.append(href)
        print(f"Found {len(urls)} potential clinic links.")
        names = set()
        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] {url}")
            driver.get(url)
            time.sleep(max(args.delay, 0))
            row = parse_page(driver.page_source)
            if row["Name of Clinic"] and row["Name of Clinic"].casefold() not in names:
                names.add(row["Name of Clinic"].casefold())
                rows.append(row)
        with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"Finished: {len(rows)} clinics saved to {args.output}")
    except Exception as exc:
        print(f"Scraping stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        driver.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())

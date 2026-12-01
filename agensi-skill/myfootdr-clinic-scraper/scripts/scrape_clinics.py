#!/usr/bin/env python3
"""Respectful MyFootDr directory scraper. Defaults to a Wayback snapshot."""
import argparse
import csv
import random
import re
import sys
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_URL = "https://web.archive.org/web/20250708180027/https://www.myfootdr.com.au/our-clinics/"
FIELDS = ["Name of Clinic", "Address", "Email", "Phone", "Services"]
USER_AGENT = "Farooq77-ClinicScraper/1.0 (local research tool; respects access restrictions)"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:1[38]00[\s-]?\d{3}[\s-]?\d{3}|(?:\+?61|0)?[2-478](?:[\s-]?\d){8})")


def clean_text(value):
    return re.sub(r"\s+", " ", value or "").strip()


def is_clinic_link(url, directory_url):
    parsed = urlparse(url)
    directory_host = urlparse(directory_url).netloc
    if parsed.scheme not in ("http", "https") or parsed.fragment or parsed.netloc != directory_host:
        return False
    low = url.lower()
    if not any(k in low for k in ("clinic", "podiatry", "podiatrist")):
        return False
    if any(k in low for k in ("about-us", "our-services", "clinical-advisory", "our-clinics")):
        return False
    return True


def fetch(session, url, timeout):
    try:
        response = session.get(url, timeout=timeout)
        if response.status_code == 403:
            print(f"Access denied (403); stopping rather than retrying or bypassing: {url}", file=sys.stderr)
            return None
        response.raise_for_status()
        return response
    except requests.RequestException as exc:
        print(f"Request failed: {url} ({exc})", file=sys.stderr)
        return None


def clinic_details(session, url, timeout):
    response = fetch(session, url, timeout)
    if response is None:
        return None
    soup = BeautifulSoup(response.text, "html.parser")
    data = dict.fromkeys(FIELDS, "")
    h1 = soup.find("h1")
    data["Name of Clinic"] = clean_text(h1.get_text(" ", strip=True) if h1 else "")

    addr = soup.find(attrs={"itemprop": "address"})
    if addr:
        data["Address"] = clean_text(addr.get_text(" ", strip=True))
    if not data["Address"]:
        for node in soup.select(".address, [class*='address']"):
            candidate = clean_text(node.get_text(" ", strip=True))
            if candidate:
                data["Address"] = candidate
                break

    mail = soup.select_one("a[href^='mailto:']")
    if mail:
        raw = mail.get("href", "").replace("mailto:", "").strip()
        match = EMAIL_RE.search(raw) or EMAIL_RE.search(mail.get_text(" ", strip=True))
        if match:
            data["Email"] = match.group(0)
    if not data["Email"]:
        match = EMAIL_RE.search(soup.get_text(" ", strip=True))
        if match:
            data["Email"] = match.group(0)

    tel = soup.select_one("a[href^='tel:']")
    if tel:
        raw = tel.get("href", "").replace("tel:", "").strip()
        raw = raw.replace("+61", "0")
        data["Phone"] = raw or clean_text(tel.get_text(" ", strip=True))
    if not data["Phone"]:
        match = PHONE_RE.search(soup.get_text(" ", strip=True))
        if match:
            data["Phone"] = match.group(0).replace("+61", "0")

    services = []
    for section in soup.select("[class*='service']"):
        services.extend(clean_text(x.get_text(" ", strip=True)) for x in section.select("li, p, span"))
    services = [s for s in services if s and len(s) < 140]
    if not services:
        for ul in soup.find_all(["ul", "ol"]):
            candidates = [clean_text(li.get_text(" ", strip=True)) for li in ul.find_all("li")]
            candidates = [s for s in candidates if 5 < len(s) < 140]
            if len(candidates) >= 3:
                services = candidates
                break
    data["Services"] = ", ".join(dict.fromkeys(services[:15]))
    return data


def main():
    parser = argparse.ArgumentParser(description="Collect MyFootDr clinic details into CSV.")
    parser.add_argument("--url", default=DEFAULT_URL, help="Directory page URL (default: archived snapshot)")
    parser.add_argument("--output", default="myfootdr_clinics.csv", help="CSV output path")
    parser.add_argument("--delay-min", type=float, default=3.0, help="Minimum pause between detail pages (seconds)")
    parser.add_argument("--delay-max", type=float, default=5.0, help="Maximum pause between detail pages (seconds)")
    parser.add_argument("--timeout", type=float, default=25.0, help="Request timeout in seconds")
    args = parser.parse_args()
    if args.delay_min < 0 or args.delay_max < args.delay_min:
        parser.error("delay values must be non-negative and delay-max >= delay-min")

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    listing = fetch(session, args.url, args.timeout)
    if listing is None:
        print("Could not retrieve directory page; no CSV written.", file=sys.stderr)
        return 2

    soup = BeautifulSoup(listing.text, "html.parser")
    clinic_urls = []
    seen = set()
    for a in soup.find_all("a", href=True):
        link = urljoin(args.url, a["href"])
        if is_clinic_link(link, args.url) and link not in seen:
            seen.add(link)
            clinic_urls.append(link)
    print(f"Found {len(clinic_urls)} potential clinic pages.")

    rows, seen_names = [], set()
    for index, clinic_url in enumerate(clinic_urls, 1):
        print(f"[{index}/{len(clinic_urls)}] {clinic_url}")
        row = clinic_details(session, clinic_url, args.timeout)
        if row and row["Name of Clinic"]:
            name_key = row["Name of Clinic"].casefold()
            if name_key not in seen_names:
                rows.append(row)
                seen_names.add(name_key)
                print(f"  -> {row['Name of Clinic']}")
        if index < len(clinic_urls):
            time.sleep(random.uniform(args.delay_min, args.delay_max))

    with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Finished: {len(rows)} clinics saved to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

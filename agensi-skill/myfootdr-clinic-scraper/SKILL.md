---
name: myfootdr-clinic-scraper
description: Scrape clinic listings from the MyFootDr clinics page and clinic detail pages into a CSV containing clinic name, address, email, phone, and services. Uses the archived source URL bundled in the script by default; use only where scraping is permitted and respect site terms, robots rules, and rate limits.
---

# MyFootDr Clinic Scraper

Use this skill when a user asks to collect clinic contact and service details from the MyFootDr clinic directory into a CSV.

## Requirements

- Python 3.9 or newer
- For the standard scraper: `requests` and `beautifulsoup4`
- For the optional browser scraper: Chrome/Chromium, Selenium, `webdriver-manager`, and `beautifulsoup4`

The scripts run locally on the buyer's computer. They do not require an Agensi tool or API key.

## Standard method (recommended)

1. Check Python is available.
2. Install dependencies if needed: `python -m pip install requests beautifulsoup4`.
3. Run from this skill folder: `python scripts/scrape_clinics.py`.
4. Default source is a Wayback Machine archive of the directory from July 8, 2025. To use a different permitted listing URL, pass `--url`.
5. CSV output defaults to `myfootdr_clinics.csv` in the current working directory. Use `--output` to change it.
6. Report the output path and number of records. Do not claim data is complete or current; it reflects the source page available at run time.

Example:
```bash
python scripts/scrape_clinics.py --output clinics.csv
```

## Browser fallback

If the standard requests/BeautifulSoup version cannot read content because it is rendered dynamically, install the optional browser dependencies:

```bash
python -m pip install selenium webdriver-manager beautifulsoup4
python scripts/scrape_clinics_selenium.py --output clinics.csv
```

The browser script requires Chrome/Chromium installed locally. Selenium may download a compatible driver.

## Output columns

The CSV contains these columns in this order:

- Name of Clinic
- Address
- Email
- Phone
- Services

Unavailable fields are left blank. The scripts deduplicate clinic page URLs and clinic names.

## Responsible use and troubleshooting

- The bundled default URL is an archived MyFootDr directory, not a promise that it represents the live directory.
- Confirm permission and the site's terms/robots rules before scraping a live site.
- Use the scripts' conservative request delays. Do not attempt to bypass access controls, CAPTCHA, rate limits, or blocks. A 403 response is treated as a signal to stop.
- If the site layout changes, inspect the HTML and update the extraction selectors. If no records are found, check connectivity and the source page before changing the script.

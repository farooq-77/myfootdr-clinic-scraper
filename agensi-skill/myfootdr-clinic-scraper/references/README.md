# Skill package notes

This skill adapts the existing public `myfootdr-clinic-scraper` project for local execution by AI coding agents.

## Source project

Repository: https://github.com/farooq-77/myfootdr-clinic-scraper

Original project contains a BeautifulSoup/requests scraper and a Selenium alternative. The skill scripts are packaged with command-line arguments and non-interactive output so agents can run them.

## Default data source

The default directory URL is a Wayback Machine snapshot from July 8, 2025. Data extracted from it is historical and may be stale. The user can supply another directory URL only when they have permission to scrape it.

## Limitations

Scraping results depend on page markup and access. Fields may be missing, pages may be unavailable, and the CSV is not independently verified. The script stops on access-denied responses rather than attempting to evade them.

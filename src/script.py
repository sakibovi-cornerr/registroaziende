import argparse
import random
import re
import time
import logging
from logging.handlers import RotatingFileHandler
from typing import List, Dict, Optional

import pandas as pd
import requests
from bs4 import BeautifulSoup
from rich.console import Console
from rich.progress import track
from rich.table import Table
from rich.logging import RichHandler
from datetime import date, datetime


""" CONFIGS """

BASE = "https://registroaziende.it/ateco/52.29.1"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

DEFAULT_START = 1
DEFAULT_END = 80
DEFAULT_OUT = "registroaziende_52_29_1.csv"

MONEY_RE = re.compile(r"[-+€\s]*([0-9.,]+)\s*([MB]|million|billion)?", re.IGNORECASE)
console = Console()


def setup_logging(log_path: str = "Logs/actions.log", level=logging.INFO) -> logging.Logger:
    logger = logging.getLogger("agency-scraper")
    logger.setLevel(level)
    logger.handlers.clear()
    
    channel = RichHandler(
        console=console,
        rich_tracebacks=True,
        show_time=True,
        show_level=True,
        show_path=True,
        markup=True
    )
    
    channel.setLevel(level=level)
    
    fh = RotatingFileHandler(
        log_path, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    fh.setLevel(level=level)
    fh.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))

    logger.addHandler(channel)
    logger.addHandler(fh)
    
    return logger

""" Helpers """

def euro_string_to_float(s: str) -> Optional[float]:
    """
    Convert "€1.54 B", "€ 850.87 M", "€170.7 million", "€216.1 million" → float EUR.
    Returns None if unparsable.
    """
    if not s:
        return None
    m = MONEY_RE.search(s)
    if not m:
        return None

    num_str, suffix = m.group(1), m.group(2)

    if "," in num_str and "." in num_str:
        num_clean = num_str.replace(",", "")
    else:
        num_clean = num_str.replace(",", ".")

    try:
        value = float(num_clean)
    except ValueError:
        return None

    mult = 1.0
    if suffix:
        sfx = suffix.lower()
        if sfx in ("b", "billion"):
            mult = 1_000_000_000
        elif sfx in ("m", "million"):
            mult = 1_000_000

    return value * mult
    
def clean_text(node) -> str:
    return " ".join(node.get_text(separator=" ", strip=True).split()) if node else ""

def parse_table(html: str, logger: logging.Logger):
    soup = BeautifulSoup(html, 'html.parser')
    table = soup.find('table', id='t2')
    
    if not table:
        logger.warning("No table found!")
        return []
    
    tbody = table.find('tbody')
    rows = tbody.find_all('tr') if tbody else []
    
    data = []
    
    for tr in rows:
        tds = tr.find_all('td')
        if len(tds) < 4:
            logger.error(f"Expected column is 4 but found only {len(tds)}")
            continue
        
        agency_link = tds[0].find("a", class_="azienda-table")
        agency = clean_text(agency_link) if agency_link else clean_text(tds[0])
        agency_url = agency_link["href"] if (agency_link and agency_link.has_attr("href")) else ""
        if agency_url.startswith("/"):
            agency_url = f"https://registroaziende.it{agency_url}"

        # City
        city_link = tds[1].find("a")
        city = clean_text(city_link) if city_link else clean_text(tds[1])

        # Province
        prov_link = tds[2].find("a")
        province = clean_text(prov_link) if prov_link else clean_text(tds[2])

        # Sales
        sales_text = clean_text(tds[3]).replace("►", "").strip()
        sales_eur = euro_string_to_float(sales_text)

        data.append(
            {
                "agency": agency,
                "city": city,
                "province": province,
                "sales_raw": sales_text,
                "sales_eur": sales_eur,
                "company_url": agency_url,
            }
        )
        
    return data


def fetch_page(session: requests.Session, page: int, logger: logging.Logger, max_retries: int = 3, timeout: int = 30) -> Optional[str]:
    url = f"{BASE}?ordering=-ultimo_fatturato&page={page}"
    for attempt in range(1, max_retries + 1):
        try:
            r = session.get(url, headers=HEADERS, timeout=timeout)
            if r.status_code == 200 and r.text:
                return r.text
            logger.warning("Status %s on page %s (attempt %s).", r.status_code, page, attempt)
        except requests.RequestException as e:
            logger.error("Request error on page %s (attempt %s): %s", page, attempt, e)
        time.sleep(min(2 ** attempt, 10) + random.uniform(0.2, 0.8))
    return None


""" Runner section """
def main():
    # Instructions and user input
    print("\nWelcome to the Registroaziende Scraper!\n")
    print("This tool will scrape company data from 'registroaziende.it'.")
    print("It will collect the information and save it into a CSV file.")
    
    # Wait for user to press Enter to continue
    input("Press Enter to start scraping...")

    # Ask for start and end page
    start_page = int(input(f"Enter the start page (default {DEFAULT_START}): ") or DEFAULT_START)
    end_page = int(input(f"Enter the end page (default {DEFAULT_END}): ") or DEFAULT_END)

    # Ask for output file name
    file_name = input(f"Enter the output CSV file name (default {DEFAULT_OUT}): ") or DEFAULT_OUT

    # Argument parsing (CLI arguments)
    parser = argparse.ArgumentParser(description="Scrape registroaziende.it (ATECO 52.29.1) pages to CSV.")
    parser.add_argument("--log", type=str, default="scraper.log", help="Log file path (rotating)")
    args = parser.parse_args()

    # Setup logging
    logger = setup_logging(args.log)

    # Start scraping
    console.rule("[bold magenta] Scraper — Let’s go! ")
    logger.info("Starting scraper | pages: %s → %s | output: %s", start_page, end_page, file_name)

    all_rows: List[Dict] = []
    with requests.Session() as s:
        for page in track(range(start_page, end_page + 1), description="Scraping pages"):
            html = fetch_page(s, page, logger)
            if html is None:
                logger.error("Failed to fetch page %s — skipping.", page)
                continue

            rows = parse_table(html, logger)
            if not rows:
                logger.warning("Parsed 0 rows on page %s.", page)
            else:
                logger.info("Parsed %s rows on page %s.", len(rows), page)
                all_rows.extend(rows)

            sleep_s = 0.7 + random.uniform(0.0, 0.6)
            logger.debug("Sleeping %.2fs", sleep_s)
            time.sleep(sleep_s)

    # Saving data into CSV
    df = pd.DataFrame(all_rows)
    df.to_csv(file_name, index=False, encoding="utf-8-sig")

    # Completion message
    console.rule("[green] Done!")
    table = Table(title="Summary", show_lines=True)
    table.add_column("Rows", justify="right")
    table.add_column("Output File", justify="left", style="cyan")
    table.add_column("Log File", justify="left", style="magenta")
    table.add_row(str(len(df)), file_name, args.log)
    console.print(table)

    logger.info("Finished. Rows: %s | CSV: %s | Log: %s", len(df), file_name, args.log)


if __name__ == "__main__":
    main()


"""
sample command:
    python script.py --log scraper.log

"""

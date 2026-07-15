"""
scrape_docs.py
Downloads key pages from the 'requests' library documentation
and saves each one as a plain text file in data/docs/

Run this with:
    python scrape_docs.py
"""

import requests
from bs4 import BeautifulSoup
import os

# A handful of core documentation pages for the 'requests' library.
# You can add more URLs here later if you want a bigger dataset.
DOC_URLS = [
    "https://requests.readthedocs.io/en/latest/user/quickstart/",
    "https://requests.readthedocs.io/en/latest/user/advanced/",
    "https://requests.readthedocs.io/en/latest/user/authentication/",
    "https://requests.readthedocs.io/en/latest/api/",
]

OUTPUT_DIR = "data/docs"


def clean_filename(url):
    """Turn a URL into a safe filename, e.g. 'quickstart.txt'"""
    parts = [p for p in url.rstrip("/").split("/") if p]
    name = parts[-1] if parts else "page"
    return name.replace(".", "_") + ".txt"


def scrape_page(url):
    """Download a page and extract just the readable text (no HTML tags)."""
    print(f"Fetching: {url}")
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # will throw an error if the page failed to load

    soup = BeautifulSoup(response.text, "html.parser")

    # Documentation sites usually put the actual content inside a <main> or
    # <div role="main"> tag. This avoids scraping navigation menus, footers, etc.
    main_content = soup.find("div", {"role": "main"}) or soup.find("main") or soup

    # get_text() strips all HTML tags and just keeps the readable text
    text = main_content.get_text(separator="\n", strip=True)
    return text


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for url in DOC_URLS:
        try:
            text = scrape_page(url)
            filename = clean_filename(url)
            filepath = os.path.join(OUTPUT_DIR, filename)

            with open(filepath, "w", encoding="utf-8") as f:
                # Save the source URL at the top of the file so we can cite it later
                f.write(f"SOURCE_URL: {url}\n\n")
                f.write(text)

            print(f"  Saved -> {filepath}")

        except Exception as e:
            print(f"  FAILED to scrape {url}: {e}")

    print("\nDone. Check the data/docs folder for .txt files.")


if __name__ == "__main__":
    main()
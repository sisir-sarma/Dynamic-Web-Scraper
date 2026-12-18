# Dynamic Web Scraper — CustomTkinter GUI

A desktop application that scrapes JavaScript-rendered quotes using Playwright,
cleans the results with Pandas, stores records in SQLite, and exports CSV files.

## Features

- CustomTkinter desktop GUI
- Playwright browser automation
- JavaScript-rendered page scraping
- Pagination (choose 1–10 pages)
- Quote, author, and tag extraction
- Pandas data cleaning and duplicate removal
- Persistent SQLite storage
- Search latest scraping results
- Browse all saved database records
- Export latest results or the full database to CSV
- Background scraping thread so the GUI remains responsive

## Requirements

- Python 3.10 or newer recommended
- Internet connection for the practice website and browser installation

## Installation (Windows / VS Code)

1. Extract the ZIP file.
2. Open the extracted `Dynamic-Web-Scraper-CustomTkinter` folder in VS Code.
3. Open the terminal in that folder.
4. (Optional but recommended) Create and activate a virtual environment:

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

5. Install Python packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

6. Install the Playwright Chromium browser:

   ```bash
   python -m playwright install chromium
   ```

## Run

```bash
python main.py
```

## Practice website

https://quotes.toscrape.com/js/

This is a public practice website intended for learning web scraping.

## Project structure

```text
Dynamic-Web-Scraper-CustomTkinter/
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
├── database/
│   └── .gitkeep
└── output/
    └── .gitkeep
```

The SQLite database (`database/quotes.db`) is created automatically on first run.
CSV files are saved to a location you choose through the Export Data page.

## Database

Table: `quotes`

| Column | Description |
|---|---|
| id | Auto-incrementing record ID |
| quote | Extracted quote |
| author | Quote author |
| tags | Comma-separated tags |
| scraped_at | SQLite insertion timestamp |

Existing records are preserved. The database has a unique constraint on
`(quote, author)` and ignores duplicate inserts.

## Notes

- The scraper uses a fixed practice URL and a maximum page count of 10.
- A working internet connection is required to scrape the site.
- If Playwright reports that Chromium is missing, rerun
  `python -m playwright install chromium`.
- The first launch may take a little longer while the browser starts.
- The application does not delete existing database records.

## Author

Sisir Sarma Turlapati

# Dynamic Web Scraper

A Python-based desktop application that scrapes dynamically loaded web content using **Playwright**, processes and cleans the extracted data with **Pandas**, and stores it in an **SQLite database**. The application provides a simple and interactive GUI built with **CustomTkinter**.

## Features

- **Dynamic Web Scraping:** Extracts content from JavaScript-rendered web pages using Playwright.
- **Pagination Support:** Scrapes multiple pages automatically.
- **Data Cleaning:** Uses Pandas to remove empty values, normalize text, and eliminate duplicate records.
- **SQLite Database:** Stores scraped records persistently in a local database.
- **Data Preview:** Displays collected records in the desktop application.
- **CSV Export:** Exports scraped data for further analysis.
- **Desktop GUI:** Easy-to-use interface built with CustomTkinter.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Playwright | Dynamic web scraping |
| Pandas | Data cleaning and processing |
| SQLite | Database storage |
| CustomTkinter | Desktop GUI |
| CSV | Data export |

## Project Structure

```text
Dynamic-Web-Scraper/
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── database/
│   └── .gitkeep
│
└── output/
    └── .gitkeep
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Dynamic-Web-Scraper.git
```

### 2. Navigate into the project folder

```bash
cd Dynamic-Web-Scraper
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install the Playwright browser

```bash
python -m playwright install chromium
```

### 5. Run the application

```bash
python main.py
```

## How It Works

1. Enter the target website URL.
2. Select the number of pages to scrape.
3. Start the scraping process.
4. Playwright loads the dynamic webpage and extracts the required information.
5. Pandas cleans and processes the extracted records.
6. The cleaned data is stored in SQLite.
7. Preview the collected data and export it to CSV.

## Database

The application automatically creates an SQLite database at:

```text
database/quotes.db
```

The database stores:
- Quote
- Author
- Tags

## Sample Website

The project uses the following practice website for demonstration:

[Quotes to Scrape – JavaScript Version](https://quotes.toscrape.com/js/)

## Future Improvements

- Support for multiple websites and configurable selectors.
- Additional filtering and search options.
- More data visualization features.
- Scheduling automated scraping jobs.

## Author

**Sisir Sarma Turlapati**

B.Tech – Computer Science and Engineering

## Disclaimer

This project is intended for educational purposes. Always respect website terms of service, robots.txt policies, and applicable data protection rules when scraping websites.

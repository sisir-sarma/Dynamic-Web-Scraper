import queue
import sqlite3
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
import pandas as pd
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


# ----------------------------- Configuration -----------------------------

APP_TITLE = "Dynamic Web Scraper"
TARGET_URL = "https://quotes.toscrape.com/js/"
BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
OUTPUT_DIR = BASE_DIR / "output"
DATABASE_PATH = DATABASE_DIR / "quotes.db"
DEFAULT_CSV_PATH = OUTPUT_DIR / "quotes.csv"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ------------------------------- Data layer -------------------------------

def create_database():
    """Create the SQLite database and table if they do not already exist."""
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote TEXT NOT NULL,
                author TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                scraped_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (quote, author)
            )
            """
        )


def clean_data(raw_records):
    """Return a cleaned DataFrame with duplicate and empty rows removed."""
    columns = ["quote", "author", "tags"]
    if not raw_records:
        return pd.DataFrame(columns=columns)

    frame = pd.DataFrame(raw_records, columns=columns)

    for column in columns:
        frame[column] = (
            frame[column]
            .fillna("")
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )

    frame = frame[(frame["quote"] != "") & (frame["author"] != "")]
    frame = frame.drop_duplicates(subset=["quote", "author"])
    return frame.reset_index(drop=True)


def save_to_database(frame):
    """Insert cleaned rows; existing quote/author pairs are left unchanged."""
    if frame.empty:
        return 0

    create_database()
    records = [
        (row.quote, row.author, row.tags)
        for row in frame.itertuples(index=False)
    ]

    with sqlite3.connect(DATABASE_PATH) as connection:
        before = connection.total_changes
        connection.executemany(
            """
            INSERT OR IGNORE INTO quotes (quote, author, tags)
            VALUES (?, ?, ?)
            """,
            records,
        )
        return connection.total_changes - before


def load_database():
    """Load all saved records from SQLite."""
    create_database()
    with sqlite3.connect(DATABASE_PATH) as connection:
        return pd.read_sql_query(
            """
            SELECT id, quote, author, tags, scraped_at
            FROM quotes
            ORDER BY id DESC
            """,
            connection,
        )


# ------------------------------ Scraper layer -----------------------------

def scrape_quotes(max_pages, notify):
    """
    Scrape the JavaScript-rendered Quotes to Scrape demo site.
    notify(event, value) sends progress updates to the GUI thread.
    """
    records = []
    pages_scraped = 0

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            page.goto(
                TARGET_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            for page_number in range(1, max_pages + 1):
                notify("status", f"Loading page {page_number} of up to {max_pages}...")

                try:
                    page.locator(".quote").first.wait_for(
                        state="visible",
                        timeout=30000,
                    )
                except PlaywrightTimeoutError:
                    if pages_scraped == 0:
                        raise RuntimeError(
                            "No quotes appeared. Check your internet connection "
                            "and try again."
                        )
                    break

                quote_cards = page.locator(".quote")
                count = quote_cards.count()
                if count == 0:
                    break

                for index in range(count):
                    card = quote_cards.nth(index)
                    quote_text = card.locator(".text").inner_text().strip()
                    author = card.locator(".author").inner_text().strip()
                    tags = card.locator(".tags .tag").all_inner_texts()

                    records.append(
                        {
                            "quote": quote_text,
                            "author": author,
                            "tags": ", ".join(tag.strip() for tag in tags),
                        }
                    )

                pages_scraped += 1
                notify("progress", pages_scraped / max_pages)
                notify(
                    "status",
                    f"Page {page_number}: collected {count} quotes "
                    f"({len(records)} total).",
                )

                if page_number >= max_pages:
                    break

                next_link = page.locator("li.next a")
                if next_link.count() == 0:
                    break

                next_link.click()
                page.locator(".quote").first.wait_for(
                    state="visible",
                    timeout=30000,
                )

        finally:
            browser.close()

    return records, pages_scraped


# ------------------------------- GUI layer --------------------------------

class DynamicScraperApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1280x800")
        self.minsize(1050, 680)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.events = queue.Queue()
        self.is_scraping = False
        self.latest_data = pd.DataFrame(columns=["quote", "author", "tags"])
        self.current_page = "Dashboard"

        self._configure_treeview()
        self._build_shell()
        self.show_dashboard()
        self.after(100, self._process_events)

    def _configure_treeview(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Treeview",
            background="#202938",
            foreground="#F4F6FA",
            fieldbackground="#202938",
            rowheight=30,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#263449",
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", "#1F6AA5")],
            foreground=[("selected", "#FFFFFF")],
        )

    def _build_shell(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=225, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="SCRAPER PRO",
            font=ctk.CTkFont(size=23, weight="bold"),
        ).pack(padx=20, pady=(35, 4), anchor="w")

        ctk.CTkLabel(
            self.sidebar,
            text="Dynamic data extraction",
            text_color="gray",
        ).pack(padx=20, pady=(0, 30), anchor="w")

        navigation = [
            ("Dashboard", self.show_dashboard),
            ("Web Scraper", self.show_scraper),
            ("Data Preview", self.show_preview),
            ("Database", self.show_database),
            ("Export Data", self.show_export),
        ]
        for label, callback in navigation:
            ctk.CTkButton(
                self.sidebar,
                text=label,
                height=43,
                anchor="w",
                command=callback,
            ).pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(
            self.sidebar,
            text="Python  •  Playwright\nPandas  •  SQLite",
            text_color="gray",
            justify="left",
        ).pack(side="bottom", padx=20, pady=(5, 25), anchor="w")

        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=28, pady=25)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    def _clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def _header(self, title, subtitle):
        header = ctk.CTkFrame(self.content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text=subtitle,
            text_color="gray",
        ).pack(anchor="w", pady=(4, 0))

    def _make_table(self, parent, columns, headings, widths):
        wrapper = ctk.CTkFrame(parent)
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_rowconfigure(0, weight=1)

        tree = ttk.Treeview(wrapper, columns=columns, show="headings")
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, minwidth=70, anchor="w")

        y_scroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        x_scroll = ttk.Scrollbar(wrapper, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        return wrapper, tree

    def show_dashboard(self):
        self.current_page = "Dashboard"
        self._clear_content()
        self._header("Dashboard", "Overview of your dynamic web scraping project.")

        data = load_database()
        total_records = len(data)
        authors = int(data["author"].nunique()) if not data.empty else 0
        tag_set = set()
        if not data.empty:
            for tag_string in data["tags"].dropna():
                tag_set.update(tag.strip() for tag in tag_string.split(",") if tag.strip())

        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure((0, 1, 2), weight=1)

        for column, (label, value) in enumerate(
            [
                ("Saved records", total_records),
                ("Unique authors", authors),
                ("Unique tags", len(tag_set)),
            ]
        ):
            card = ctk.CTkFrame(body, corner_radius=12)
            card.grid(row=0, column=column, sticky="ew", padx=7, pady=7)
            ctk.CTkLabel(card, text=label, text_color="gray").pack(
                anchor="w", padx=18, pady=(18, 5)
            )
            ctk.CTkLabel(
                card,
                text=str(value),
                font=ctk.CTkFont(size=32, weight="bold"),
            ).pack(anchor="w", padx=18, pady=(0, 18))

        info = ctk.CTkFrame(body, corner_radius=12)
        info.grid(row=1, column=0, columnspan=3, sticky="ew", padx=7, pady=18)
        ctk.CTkLabel(
            info,
            text="About this application",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(18, 8))
        ctk.CTkLabel(
            info,
            text=(
                "Playwright loads JavaScript-rendered pages and extracts quotes, "
                "authors and tags. Pandas cleans the extracted records, SQLite "
                "stores them persistently, and the Export page creates CSV files.\n\n"
                f"Practice website: {TARGET_URL}"
            ),
            justify="left",
            wraplength=850,
        ).pack(anchor="w", padx=20, pady=(0, 18))

        ctk.CTkButton(
            body,
            text="Open Web Scraper",
            width=190,
            height=42,
            command=self.show_scraper,
        ).grid(row=2, column=0, sticky="w", padx=7, pady=5)

    def show_scraper(self):
        self.current_page = "Web Scraper"
        self._clear_content()
        self._header("Web Scraper", "Scrape a JavaScript-rendered practice website.")

        panel = ctk.CTkFrame(self.content, corner_radius=12)
        panel.grid(row=1, column=0, sticky="new", padx=7, pady=7)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel,
            text="Target website",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=22, pady=(22, 7))

        self.url_entry = ctk.CTkEntry(panel, height=40)
        self.url_entry.grid(row=1, column=0, sticky="ew", padx=22)
        self.url_entry.insert(0, TARGET_URL)
        self.url_entry.configure(state="disabled")

        ctk.CTkLabel(
            panel,
            text="Maximum pages (1–10)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=2, column=0, sticky="w", padx=22, pady=(20, 7))

        self.pages_entry = ctk.CTkEntry(panel, height=40, width=150)
        self.pages_entry.grid(row=3, column=0, sticky="w", padx=22)
        self.pages_entry.insert(0, "3")

        self.start_button = ctk.CTkButton(
            panel,
            text="Start scraping",
            height=44,
            command=self.start_scraping,
        )
        self.start_button.grid(row=4, column=0, sticky="ew", padx=22, pady=(22, 12))

        self.progress_bar = ctk.CTkProgressBar(panel)
        self.progress_bar.grid(row=5, column=0, sticky="ew", padx=22, pady=8)
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(
            panel,
            text="Ready to scrape.",
            text_color="gray",
            wraplength=850,
        )
        self.status_label.grid(row=6, column=0, sticky="w", padx=22, pady=(5, 22))

    def start_scraping(self):
        if self.is_scraping:
            return

        try:
            max_pages = int(self.pages_entry.get().strip())
            if not 1 <= max_pages <= 10:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid page count",
                "Enter a whole number between 1 and 10.",
                parent=self,
            )
            return

        self.is_scraping = True
        self.start_button.configure(state="disabled", text="Scraping...")
        self.progress_bar.set(0)
        self.status_label.configure(text="Starting browser...", text_color="orange")

        thread = threading.Thread(
            target=self._scraping_worker,
            args=(max_pages,),
            daemon=True,
        )
        thread.start()

    def _scraping_worker(self, max_pages):
        try:
            def notify(event, value):
                self.events.put((event, value))

            raw_records, pages_scraped = scrape_quotes(max_pages, notify)
            cleaned = clean_data(raw_records)
            inserted = save_to_database(cleaned)

            self.events.put(
                (
                    "success",
                    {
                        "raw_count": len(raw_records),
                        "clean_count": len(cleaned),
                        "inserted": inserted,
                        "pages": pages_scraped,
                        "data": cleaned,
                    },
                )
            )
        except Exception as error:
            self.events.put(("error", str(error)))

    def _process_events(self):
        try:
            while True:
                event, value = self.events.get_nowait()

                if event == "status" and hasattr(self, "status_label"):
                    self.status_label.configure(text=value)

                elif event == "progress" and hasattr(self, "progress_bar"):
                    self.progress_bar.set(value)

                elif event == "success":
                    self.latest_data = value["data"]
                    self.is_scraping = False
                    if hasattr(self, "start_button") and self.start_button.winfo_exists():
                        self.start_button.configure(state="normal", text="Start scraping")
                    if hasattr(self, "progress_bar") and self.progress_bar.winfo_exists():
                        self.progress_bar.set(1)
                    if hasattr(self, "status_label") and self.status_label.winfo_exists():
                        self.status_label.configure(
                            text="Scraping and saving completed.",
                            text_color="#2CC985",
                        )
                    messagebox.showinfo(
                        "Scraping completed",
                        f"Pages scraped: {value['pages']}\n"
                        f"Records extracted: {value['raw_count']}\n"
                        f"Clean records: {value['clean_count']}\n"
                        f"New records saved to SQLite: {value['inserted']}",
                        parent=self,
                    )

                elif event == "error":
                    self.is_scraping = False
                    if hasattr(self, "start_button") and self.start_button.winfo_exists():
                        self.start_button.configure(state="normal", text="Start scraping")
                    if hasattr(self, "status_label") and self.status_label.winfo_exists():
                        self.status_label.configure(
                            text="Scraping failed. See the error message.",
                            text_color="#E05A5A",
                        )
                    messagebox.showerror("Scraping error", value, parent=self)

        except queue.Empty:
            pass

        if self.winfo_exists():
            self.after(100, self._process_events)

    def show_preview(self):
        self.current_page = "Data Preview"
        self._clear_content()
        self._header("Data Preview", "Search the latest scraping results.")

        body = ctk.CTkFrame(self.content, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        controls = ctk.CTkFrame(body, fg_color="transparent")
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        search_entry = ctk.CTkEntry(
            controls,
            width=360,
            height=38,
            placeholder_text="Search quote, author or tag...",
        )
        search_entry.pack(side="left", padx=(0, 8))

        wrapper, tree = self._make_table(
            body,
            ("quote", "author", "tags"),
            ("Quote", "Author", "Tags"),
            (650, 180, 250),
        )
        wrapper.grid(row=1, column=0, sticky="nsew")

        def populate(frame):
            tree.delete(*tree.get_children())
            for row in frame.itertuples(index=False):
                tree.insert("", "end", values=(row.quote, row.author, row.tags))

        def search():
            term = search_entry.get().strip()
            frame = self.latest_data.copy()
            if term:
                mask = pd.Series(False, index=frame.index)
                for column in ("quote", "author", "tags"):
                    mask |= frame[column].str.contains(
                        term, case=False, na=False, regex=False
                    )
                frame = frame[mask]
            populate(frame)

        ctk.CTkButton(controls, text="Search", command=search).pack(side="left", padx=4)
        ctk.CTkButton(
            controls,
            text="Show all",
            fg_color="gray",
            hover_color="#555555",
            command=lambda: (search_entry.delete(0, "end"), populate(self.latest_data)),
        ).pack(side="left", padx=4)

        populate(self.latest_data)

    def show_database(self):
        self.current_page = "Database"
        self._clear_content()
        self._header("SQLite Database", "All records saved across application sessions.")

        frame = ctk.CTkFrame(self.content, fg_color="transparent")
        frame.grid(row=1, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)

        data = load_database()
        ctk.CTkLabel(
            frame,
            text=f"Total saved records: {len(data)}",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))

        wrapper, tree = self._make_table(
            frame,
            ("id", "quote", "author", "tags", "scraped_at"),
            ("ID", "Quote", "Author", "Tags", "Saved at"),
            (60, 480, 170, 220, 180),
        )
        wrapper.grid(row=1, column=0, sticky="nsew")

        for row in data.itertuples(index=False):
            tree.insert(
                "",
                "end",
                values=(row.id, row.quote, row.author, row.tags, row.scraped_at),
            )

    def show_export(self):
        self.current_page = "Export Data"
        self._clear_content()
        self._header("Export Data", "Save latest results or the complete SQLite database.")

        panel = ctk.CTkFrame(self.content, corner_radius=12)
        panel.grid(row=1, column=0, sticky="new", padx=7, pady=7)

        ctk.CTkLabel(
            panel,
            text=f"Latest scraping results: {len(self.latest_data)} records",
            text_color="gray",
        ).pack(anchor="w", padx=22, pady=(22, 12))

        ctk.CTkButton(
            panel,
            text="Export latest scraping results",
            height=42,
            command=lambda: self.export_frame(self.latest_data, "quotes.csv"),
        ).pack(fill="x", padx=22, pady=8)

        ctk.CTkButton(
            panel,
            text="Export entire SQLite database",
            height=42,
            command=lambda: self.export_frame(load_database(), "all_quotes.csv"),
        ).pack(fill="x", padx=22, pady=(8, 22))

    def export_frame(self, frame, default_name):
        if frame.empty:
            messagebox.showwarning(
                "No data",
                "There are no records available to export.",
                parent=self,
            )
            return

        destination = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV files", "*.csv")],
        )
        if not destination:
            return

        try:
            frame.to_csv(destination, index=False, encoding="utf-8-sig")
            messagebox.showinfo(
                "Export successful",
                f"CSV saved successfully:\n{destination}",
                parent=self,
            )
        except (OSError, PermissionError) as error:
            messagebox.showerror(
                "Export failed",
                str(error),
                parent=self,
            )

    def on_close(self):
        if self.is_scraping:
            messagebox.showwarning(
                "Scraping in progress",
                "Please wait for the scraping task to finish before closing.",
                parent=self,
            )
            return
        self.destroy()


if __name__ == "__main__":
    create_database()
    app = DynamicScraperApp()
    app.mainloop()

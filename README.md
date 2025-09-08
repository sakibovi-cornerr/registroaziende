
````markdown
# 🚀 Registroaziende Scraper

This tool collects company data from **registroaziende.it** (ATECO 52.29.1) and saves it into a **CSV file**.  
You can open the CSV in **Excel**, **Google Sheets**, or any spreadsheet program.

---

## 📦 Requirements (one-time setup)

1. Install **Python 3** (if not already installed):
   - [Download Python](https://www.python.org/downloads/)  
   - During installation, **check the box** “Add Python to PATH”.

2. Open a **Terminal / Command Prompt**:
   - Windows: search for `cmd`
   - Mac: open **Terminal** app
   - Linux: open your shell

3. Install required libraries (only once):
   ```bash
 ```` install all package together: pip install -r requirements.txt```

````

---

## ▶️ How to Run

1. Place the provided file `script.py` in a folder of your choice.
2. Open **Terminal / Command Prompt** in that folder.
3. Run the script like this:

   ```bash
   python script.py --start 1 --end 80 --out results.csv
   ```

   * `--start` → First page to scrape (default: 1)
   * `--end` → Last page to scrape (default: 80)
   * `--out` → Output file name (CSV)

👉 Example:

```bash
python script.py --start 1 --end 80 --out registroaziende.csv
```

---

## 📂 Output

* The script will create a **CSV file** (example: `registroaziende.csv`) in the same folder.
* The file can be opened with Excel. It will contain:

| agency | city | province | sales\_raw | sales\_eur | company\_url |
| ------ | ---- | -------- | ---------- | ---------- | ------------ |

---

## 📝 Logs

* While running, the script shows **colorful progress** in the terminal.
* It also creates a log file `scraper.log` with detailed information (rotates automatically when large).

---

## ⚠️ Notes

* Please run the script responsibly (it waits between requests to avoid stressing the server).
* Do not close the terminal until the script finishes.
* If something goes wrong, check the `actions.log` file for details.

---

✅ That’s it — just run the command, wait a few minutes, and you’ll get your CSV file ready to use!

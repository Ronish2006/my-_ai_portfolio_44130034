# 🌾 Crop Yield Advisory Assistant (AI-15)

An AI-powered agriculture data analysis and bilingual advisory web application built with **Streamlit**, **Pandas**, and the **Groq API** (`openai/gpt-oss-20b`). It helps agriculture officers analyze farm records, flag low-yield farms (`< 80%` of district average yield), and generate cautious, plain-language advisories with farmer follow-up questions in **English** alongside **Tamil** or **Hindi**.

---

## Live Demo & Streamlit URL

- **Streamlit Community Cloud URL:** `[Add your deployed Streamlit URL here, e.g., https://your-app-name.streamlit.app/]`
- **Local URL (when running in VS Code):** `http://localhost:8501`

---

## Key Features

- **CSV Dataset Loader & Validation:** Loads `data/crop_yield.csv` by default or accepts user-uploaded CSV files with schema validation (`farm_id`, `district`, `crop`, `season`, `rainfall_mm`, `fertilizer_kg`, `yield_qtl`) and graceful handling for empty or malformed files.
- **Yield Analytics & Visual Comparisons:** Computes farm metrics, crop-level average yields, and district-level yield bar charts.
- **Automated Low-Yield Flagging:** Identifies farms producing less than `80%` of their district's average yield (`yield_qtl < 0.8 * district_average`), including edge cases such as single-farm districts and missing rainfall records.
- **Cautious AI Advisory Generation:** Uses Groq (`openai/gpt-oss-20b`) to summarize only what the farm data shows—using tentative phrasing (*"data suggests"*), avoiding definite cause claims, and never recommending specific pesticides or chemical doses.
- **Side-by-Side Regional Translation:** Translates advisories and officer-to-farmer follow-up questions into **Tamil** or **Hindi** side by side with the English text.

---

## Project Structure

```text
Crop Yield Advisory Assistant/
├── .streamlit/
│   └── secrets.toml        # Local Groq API key (ignored by Git)
├── data/
│   └── crop_yield.csv      # Synthetic farm yield dataset (101 rows)
├── prompts/
│   └── prompts.md          # Prompt templates for advisory & translation
├── .env.example            # Environment variable template
├── .gitignore              # Excludes secrets.toml, .env, and cache files
├── app.py                  # Full-stack Streamlit UI, Pandas logic & Groq integration
├── generate_data.py        # Script to generate data/crop_yield.csv
├── README.md               # Project documentation
├── requirements.txt        # Python dependencies
└── test-log.md             # End-to-end test cases and verification log

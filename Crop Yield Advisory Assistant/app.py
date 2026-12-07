import os
import pandas as pd
import streamlit as st
from groq import Groq

st.set_page_config(
    page_title="Crop Yield Advisory Assistant",
    page_icon="🌾",
    layout="wide",
)

MODEL_NAME = "openai/gpt-oss-20b"

REQUIRED_COLUMNS = [
    "farm_id",
    "district",
    "crop",
    "season",
    "rainfall_mm",
    "fertilizer_kg",
    "yield_qtl",
]


def get_api_key() -> str | None:
    try:
        if "GROQ_API_KEY" in st.secrets and st.secrets["GROQ_API_KEY"]:
            return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:
        pass
    env_key = os.getenv("GROQ_API_KEY")
    return env_key.strip() if env_key else None


def load_csv_safely(source) -> tuple[pd.DataFrame | None, str | None]:
    try:
        loaded = pd.read_csv(source)
        if loaded is None or loaded.empty:
            return None, "The CSV file is empty or has no rows."
        return loaded, None
    except pd.errors.EmptyDataError:
        return None, "CSV file is empty (no columns to parse). Run generate_data.py or upload a valid CSV."
    except FileNotFoundError:
        return None, "data/crop_yield.csv was not found. Run generate_data.py or upload a CSV."
    except Exception as exc:
        return None, f"Could not read CSV file: {exc}"


def build_advisory_prompt(row: pd.Series) -> str:
    rainfall_val = "missing in record" if pd.isna(row["rainfall_mm"]) else f"{row['rainfall_mm']} mm"
    fertilizer_val = "missing in record" if pd.isna(row["fertilizer_kg"]) else f"{row['fertilizer_kg']} kg/acre"
    return (
        "You are an agriculture data assistant helping an agriculture officer.\n"
        "Follow these strict rules:\n"
        "1. Describe ONLY what the provided farm data shows.\n"
        "2. Do NOT state definite causes; use tentative wording such as 'data suggests'.\n"
        "3. Do NOT recommend specific pesticides or specific chemical/fertilizer doses.\n"
        "4. Write a short plain-language advisory for this flagged low-yield farm and list 3-4 "
        "practical questions for the officer to ask the farmer to explore possible reasons.\n\n"
        f"Farm ID: {row['farm_id']}\n"
        f"District: {row['district']}\n"
        f"Crop: {row['crop']}\n"
        f"Season: {row['season']}\n"
        f"Rainfall: {rainfall_val}\n"
        f"Fertilizer: {fertilizer_val}\n"
        f"Yield: {row['yield_qtl']} qtl/acre\n"
        f"District Average Yield: {row['district_average']:.2f} qtl/acre\n"
    )


def build_translation_prompt(advisory_text: str, language: str) -> str:
    return (
        f"Translate the following agriculture advisory into natural, plain {language}. "
        "Keep the tentative phrasing ('data suggests') and do not add pesticide or dose recommendations. "
        "Return only the translated text.\n\n"
        f"{advisory_text}"
    )


def call_groq(prompt: str, api_key: str) -> tuple[str | None, str | None]:
    try:
        client = Groq(api_key=api_key)
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        text = resp.choices[0].message.content
        if not text or not text.strip():
            return None, "Groq returned an empty response."
        return text.strip(), None
    except Exception as exc:
        return None, f"Groq API error: {exc}"


st.title("🌾 Crop Yield Advisory Assistant")
st.write("Analyse farm data, identify low-yield farms (< 80% of district average), and generate bilingual advisories.")

api_key = get_api_key()
if not api_key:
    st.warning("GROQ_API_KEY not found in .streamlit/secrets.toml or environment variables. AI advisory requires a key.")

st.subheader("1. Upload Farm Dataset")
uploaded_file = st.file_uploader("Upload crop_yield.csv", type=["csv"])

df = None
if uploaded_file is not None:
    df, err = load_csv_safely(uploaded_file)
    if err:
        st.error(err)
        st.stop()
elif os.path.exists("data/crop_yield.csv"):
    df, err = load_csv_safely("data/crop_yield.csv")
    if err:
        st.error(err)
        st.stop()
    st.info("Default dataset (data/crop_yield.csv) loaded.")
else:
    st.warning("Please upload a CSV dataset or run generate_data.py to create data/crop_yield.csv.")
    st.stop()

missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
if missing:
    st.error(f"Missing required columns: {', '.join(missing)}")
    st.stop()

st.success("Dataset loaded successfully!")

numeric_columns = ["rainfall_mm", "fertilizer_kg", "yield_qtl"]
for col in numeric_columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["farm_id", "district", "crop", "yield_qtl"]).copy()
if df.empty:
    st.error("No valid farm records found after checking required fields.")
    st.stop()

st.subheader("2. Farm Dataset")
st.dataframe(df, use_container_width=True)

st.subheader("3. Farm Summary")
col1, col2, col3 = st.columns(3)
col1.metric("Total Farms", len(df))
col2.metric("Total Districts", df["district"].nunique())
col3.metric("Average Yield", f"{df['yield_qtl'].mean():.2f} qtl")

st.subheader("4. Average Yield by Crop")
crop_avg = df.groupby("crop")["yield_qtl"].mean()
st.bar_chart(crop_avg)

st.subheader("5. District Yield Comparison")
district_avg = df.groupby("district")["yield_qtl"].mean()
st.bar_chart(district_avg)

st.subheader("6. Low-Yield Farms (< 80% of District Average)")
df["district_average"] = df.groupby("district")["yield_qtl"].transform("mean")
df["yield_status"] = "Normal"
df.loc[df["yield_qtl"] < 0.8 * df["district_average"], "yield_status"] = "Low Yield"

low_yield = df[df["yield_status"] == "Low Yield"].copy()
st.dataframe(low_yield, use_container_width=True)
st.metric("Low-Yield Farms", len(low_yield))

if not low_yield.empty:
    st.subheader("7. AI Advisory & Translation")
    selected_farm = st.selectbox("Select a low-yield farm", options=low_yield["farm_id"].tolist())
    target_lang = st.selectbox("Translate advisory to", ["Tamil", "Hindi"])

    if st.button("Generate Advisory"):
        if not api_key:
            st.error("Please configure GROQ_API_KEY in .streamlit/secrets.toml or App Secrets first.")
        else:
            row = low_yield[low_yield["farm_id"] == selected_farm].iloc[0]
            with st.spinner("Generating advisory and translation..."):
                en_adv, adv_err = call_groq(build_advisory_prompt(row), api_key)
                if adv_err:
                    st.error(adv_err)
                else:
                    reg_adv, trans_err = call_groq(build_translation_prompt(en_adv, target_lang), api_key)
                    c_left, c_right = st.columns(2)
                    with c_left:
                        st.markdown("**English Advisory**")
                        st.write(en_adv)
                    with c_right:
                        st.markdown(f"**{target_lang} Advisory**")
                        if trans_err:
                            st.error(trans_err)
                        else:
                            st.write(reg_adv)

st.divider()
st.caption(
    "Responsible AI Note: Observations are based only on the provided dataset and use cautious language. "
    "Local agriculture experts must confirm any field action; no specific pesticides or doses are recommended."
)
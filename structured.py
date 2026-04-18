import polars as pl
from pathlib import Path  # easy way to handle file paths and extensions
from charset_normalizer import from_path #easy way to detect file encodings

# --- THE FRONT DOOR ---

def structured(file):
    """Master Engine: Extracts, cleans, and transforms data into Markdown."""
    df = structured_open(file)
    cleaned_df = clean(df)
    return to_markdown(cleaned_df)

# --- PHASE 1: EXTRACTION ---

def structured_open(file):
    path = Path(file)
    if not path.is_file():
        raise FileNotFoundError(f"File does not exist: {file}")    
    if path.stat().st_size == 0:
        raise ValueError(f"File is empty: {file}") 
     
    ext = path.suffix.lower()

    if ext == '.csv':
        return csv_opener(file, ',')
    elif ext == '.tsv':
        return csv_opener(file, '\t')    
    elif ext == '.json':
        return pl.read_json(file)
    elif ext == '.jsonl':
        return pl.read_ndjson(file)
    elif ext in ['.xlsx', '.xls']:
        return excel_opener(file)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

def csv_opener(file, sep):
    try:
        return pl.read_csv(file, separator=sep)
    except Exception:
        result = from_path(file).best()
        encoding = result.encoding if result is not None else "utf-8"
        return pl.read_csv(file, separator=sep, encoding=encoding)

def excel_opener(file):
    try:
        # Added calamine for maximum speed and stability
        return pl.read_excel(file, sheet_id=1, engine="calamine")
    except Exception:
        raise ValueError("File is either encrypted or broken") 

# --- PHASE 2: CLEANING ---

def clean(df):
    NULL_PATTERN = r"(?i)^(n/a|na|null|none|missing|unknown|tbd|tba|\-+|\?+|#n/a|#value!|#ref!|#div/0!|undefined|blank|)$"

    df = df.with_columns([
        pl.col(col).str.replace(NULL_PATTERN, "").replace("", None)
        for col in df.columns
        if df[col].dtype == pl.String # Fixed: Utf8 is deprecated
    ])

    # Drop completely null rows and columns
    df = df.filter(~pl.all_horizontal(pl.all().is_null()))
    df = df[[col for col in df.columns if df[col].null_count() < len(df)]]

    # Drop rows/columns that are 80% or more null
    df = df[[
        col for col in df.columns
        if df[col].null_count() / len(df) < 0.8
    ]]
    df = df.filter(
        (pl.sum_horizontal(pl.all().is_null()) / len(df.columns)) < 0.8
    )

    # Standardize column names (Safe Polars Method)
    clean_headers = {c: c.strip().lower().replace(" ", "_") for c in df.columns}
    df = df.rename(clean_headers)
    
    # Drop unnamed columns
    df = df[[col for col in df.columns if not col.startswith("unnamed")]]

    # Strip whitespace from string columns
    df = df.with_columns([
        pl.col(col).str.strip_chars()
        for col in df.columns
        if df[col].dtype == pl.String 
    ])

    # Replace nulls in string columns with empty string
    df = df.with_columns([
        pl.col(col).fill_null("")
        for col in df.columns
        if df[col].dtype == pl.String 
    ])

    return df.unique()  

# --- PHASE 3: TRANSFORMATION ---

def to_markdown(df: pl.DataFrame) -> str:
    """Helper: Converts a Polars DataFrame to a Markdown table string."""
    headers = "| " + " | ".join(df.columns) + " |"
    separator = "| " + " | ".join(["---"] * len(df.columns)) + " |"
    
    rows = []
    for row in df.iter_rows():
        # Remove stray pipes so markdown table doesn't break
        safe_row = [str(item).replace("|", "") if item is not None else "" for item in row]
        rows.append("| " + " | ".join(safe_row) + " |")
        
    return "\n".join([headers, separator] + rows)
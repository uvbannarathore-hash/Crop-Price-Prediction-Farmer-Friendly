
import requests
import pandas as pd
import os
from datetime import datetime, timedelta
import time

API_KEY = os.getenv("DATA_GOV_API_KEY")

# Candidate resource IDs to try (order matters)
RESOURCE_IDS = [
    "35985678-0d79-46b4-9ed6-6f13308a1d24",  # variety-wise commodity dataset (data.gov.in)
    "9ef84268-d588-465a-a308-a864a43d0070"   # other resource you had (may be current-only)
]


# Base pattern for API
BASE_API_TEMPLATE = "https://api.data.gov.in/resource/{resource_id}"

# OUTPUT files
OUTPUT_CSV = "mp_variety_prices_history.csv"
FAILED_LOG = "failed_dates.log"
PROCESSED_LOG = "processed_dates.log"

# API request limits
PAGE_LIMIT = 1000
REQUEST_SLEEP = 0.5  # seconds between paged requests to be polite

# Utility helpers
def read_processed_dates():
    s = set()
    if os.path.exists(PROCESSED_LOG):
        with open(PROCESSED_LOG, "r", encoding="utf-8") as f:
            for line in f:
                s.add(line.strip())
    return s

def mark_processed(date_str):
    with open(PROCESSED_LOG, "a", encoding="utf-8") as f:
        f.write(date_str + "\n")

def log_failed(date_str, reason="no_data_or_mismatch"):
    with open(FAILED_LOG, "a", encoding="utf-8") as f:
        f.write(f"{date_str}\t{reason}\n")

def parse_date_fields(df):
    """Try to normalize date field names to a single column for Arrival date (returns lowercased col name or None)."""
    candidates = [c for c in df.columns if c.lower().replace("_", "").replace(" ", "") in ("arrivaldate", "arrival_date", "arrivaldate")]
    if candidates:
        return candidates[0]
    # sometimes APIs use different names (Arrival_Date in uppercase)
    for c in df.columns:
        if "arrival" in c.lower() and "date" in c.lower():
            return c
    return None

def api_fetch_page(resource_id, state, date_str, offset=0, limit=PAGE_LIMIT, date_format="dmy"):
    """
    Calls the data.gov.in API for a page.
    date_format: "dmy" => dd/mm/YYYY (used by some resources), "ymd" => YYYY-MM-DD (others)
    """
    base = BASE_API_TEMPLATE.format(resource_id=resource_id)
    params = {
        "api-key": API_KEY,
        "format": "json",
        "offset": offset,
        "limit": limit,
    }
    # many data.gov.in commodity resources expect dd/mm/YYYY for Arrival_Date
    if date_format == "dmy":
        params["filters[Arrival_Date]"] = date_str  # dd/mm/YYYY
    else:
        params["filters[arrival_date]"] = date_str  # yyyy-mm-dd (fallback)
    params["filters[State]"] = state

    try:
        resp = requests.get(base, params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        # propagate exception info up as None
        return {"error": str(e)}

def normalize_arrival_date(value):
    """Turn many possible arrival date strings into YYYY-MM-DD or None"""
    if pd.isna(value):
        return None
    s = str(value).strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except Exception:
            pass
    # try to extract numbers
    try:
        dt = pd.to_datetime(s, dayfirst=True, errors="coerce")
        if pd.isna(dt):
            return None
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return None

def fetch_day(state, target_date):
    """
    Attempt to fetch all pages for target_date. Returns tuple(success_bool, dataframe_or_None, reason)
    - It tries resource IDs in order.
    - Verifies that arrival_date in returned rows match target_date (YYYY-MM-DD)
    """
    target_ymd = target_date.strftime("%Y-%m-%d")
    # two date formats to try
    dmy = target_date.strftime("%d/%m/%Y")  # dd/mm/YYYY
    ymd = target_date.strftime("%Y-%m-%d")

    for resource_id in RESOURCE_IDS:
        # try dd/mm/YYYY first (common)
        accumulated = []
        offset = 0
        used_date_format = "dmy"
        while True:
            resp = api_fetch_page(resource_id, state, dmy, offset=offset, limit=PAGE_LIMIT, date_format="dmy")
            if resp is None:
                break
            if "error" in resp:
                # API error with this resource — break to try next resource id
                break
            records = resp.get("records", [])
            if not records:
                break
            accumulated.extend(records)
            offset += len(records)
            if len(records) < PAGE_LIMIT:
                break
            time.sleep(REQUEST_SLEEP)

        # if nothing found with dmy, try ymd (some resources accept yyyy-mm-dd)
        if not accumulated:
            accumulated = []
            offset = 0
            used_date_format = "ymd"
            while True:
                resp = api_fetch_page(resource_id, state, ymd, offset=offset, limit=PAGE_LIMIT, date_format="ymd")
                if resp is None or "error" in resp:
                    break
                records = resp.get("records", [])
                if not records:
                    break
                accumulated.extend(records)
                offset += len(records)
                if len(records) < PAGE_LIMIT:
                    break
                time.sleep(REQUEST_SLEEP)

        if not accumulated:
            # try next resource id
            continue

        # convert to DataFrame and verify arrival dates
        df = pd.DataFrame(accumulated)
        arrival_col = parse_date_fields(df)
        if arrival_col is None:
            # cannot find arrival date column — accept cautiously but log reason
            reason = f"no_arrival_col_resource_{resource_id}"
            return True, df, reason

        # normalize and check at least one row matching date
        df["_arrival_norm"] = df[arrival_col].apply(normalize_arrival_date)
        # count matching rows
        match_count = df[df["_arrival_norm"] == target_ymd].shape[0]

        if match_count > 0:
            # keep only rows that match the requested date (avoid accidental current-day rows)
            df_good = df[df["_arrival_norm"] == target_ymd].copy()
            # drop helper column and keep original date col
            df_good.drop(columns=["_arrival_norm"], inplace=True, errors="ignore")
            return True, df_good, f"resource_{resource_id}_used_{used_date_format}"
        else:
            # If none matched the requested date, maybe the resource is current-only (returns today's date)
            # We consider this a non-success for this target date and try next resource id
            continue

    # if we reach here: none of resource ids returned matching rows
    return False, None, "no_resource_returned_requested_date"

def ensure_header_written(df):
    """Write header if file doesn't exist"""
    write_header = not os.path.exists(OUTPUT_CSV) or os.path.getsize(OUTPUT_CSV) == 0
    df.to_csv(OUTPUT_CSV, mode="a", header=write_header, index=False)

def main_fetch(state="Madhya Pradesh", start_date="2007-01-01", end_date=None):
    """
    Main driver.
    - start_date and end_date in YYYY-MM-DD
    """
    if end_date is None:
        end_date = datetime.today().strftime("%Y-%m-%d")
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")

    processed = read_processed_dates()
    current = start_dt
    total_days = (end_dt - start_dt).days + 1
    day_index = 0

    while current <= end_dt:
        day_index += 1
        date_str = current.strftime("%Y-%m-%d")
        # skip if already processed
        if date_str in processed:
            print(f"[{day_index}/{total_days}] Skipping {date_str} (already processed)")
            current += timedelta(days=1)
            continue

        print(f"[{day_index}/{total_days}] Fetching {date_str} ...")
        success, df_day, reason = fetch_day(state, current)

        if success and df_day is not None and not df_day.empty:
            # ensure header then append
            try:
                ensure_header_written(df_day)
                # mark processed
                mark_processed(date_str)
                print(f"  ✅ Saved {len(df_day)} rows for {date_str} ({reason})")
            except Exception as e:
                print(f"  ⚠ Error saving {date_str}: {e}")
                log_failed(date_str, reason=f"save_error:{e}")
        else:
            print(f"  ❌ No matching data for {date_str} — logged for later ({reason})")
            log_failed(date_str, reason=reason)
            # still mark processed to avoid infinite retry loops; comment next line if you want retries
            mark_processed(date_str)

        # move to next date
        current += timedelta(days=1)
        # small sleep to avoid hammering API
        time.sleep(0.2)

    print("Done. Output CSV:", OUTPUT_CSV)
    print("Failed dates logged to:", FAILED_LOG)
    print("Processed dates log:", PROCESSED_LOG)

if __name__ == "__main__":
    # Example usage: fetch from 2007-01-01 up to today (change as needed)
    main_fetch(state="Madhya Pradesh", start_date="2023-01-01", end_date=None)

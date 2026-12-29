import csv
import io
import json
import re
from datetime import datetime, timedelta, timezone
from app.validation import CORE

IST = timezone(timedelta(hours=5, minutes=30))
NAME_RE = re.compile(r"^(?P<key>[A-Za-z0-9_-]+)_(?P<ts>\d{4}_\d{2}_\d{2}_\d{6})\.(?P<ext>csv|txt|json)$",
                     re.IGNORECASE)
MAX_BYTES = 5_000_000
MAX_ROWS = 10_000

class FileError(ValueError):
    pass

def parse_filename(name: str, now: datetime | None = None):
    m = NAME_RE.match(name or "")
    if not m:
        raise FileError("filename must look like name_YYYY_MM_DD_HHMMSS.csv, .txt or .json")
    try:
        ts = datetime.strptime(m["ts"], "%Y_%m_%d_%H%M%S").replace(tzinfo=IST)
    except ValueError:
        raise FileError("invalid date or time in filename")
    if ts > (now or datetime.now(IST)):
        raise FileError("filename timestamp is in the future")
    return m["key"].lower(), ts, m["ext"].lower()

def parse_rows(data: bytes, ext: str) -> list[dict]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FileError("file is not valid UTF-8 text")
    if ext == "json":
        try:
            rows = json.loads(text)
        except json.JSONDecodeError:
            raise FileError("file is not valid JSON")
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise FileError("JSON must be a list of objects")
    else:
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames is None:
            raise FileError("file is empty")
        names = [h.strip().lower() for h in reader.fieldnames]
        missing = [c for c in CORE if c not in names]
        if missing:
            raise FileError("missing columns: " + ", ".join(missing))
        rows = list(reader)
    if not rows:
        raise FileError("file has no rows")
    if len(rows) > MAX_ROWS:
        raise FileError("too many rows")
    # lower-case the headers; drop stray cells that have no header
    return [{str(k).strip().lower(): v for k, v in r.items() if k is not None} for r in rows]
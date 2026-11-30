"""Fetch the past Wordle answers list from Five Forks and rebuild history.csv.

Source: https://www.fiveforks.com/wordle/
  - The page carries both an alphabetical list and a chronological list of
    all past used Wordle answers "through yesterday" (no spoiler for today).
  - Chronological entries are one per line, newest first:
        WORD 1988 11/28/26
    (five-letter word, puzzle number, date MM/DD/YY)
  - Repeated answers are marked with "@" next to the word.
  - A few puzzle numbers carry a suffix (e.g. 241a / 241b) for the days
    where NYT changed the answer mid-day; both words are real answers.

Output: history.csv in the same format as before -- a single row of
comma-separated, alphabetically sorted, de-duplicated words.

Safety: the new list is written only if it parses cleanly and is at least
as large as the existing history.csv, so a changed page layout can never
silently shrink the list.
"""

import csv
import os
import re
import sys

import requests
from bs4 import BeautifulSoup

URL = "https://www.fiveforks.com/wordle/"
HISTORY_PATH = "history.csv"
MIN_WORDS = 1500  # sanity floor; the real list is well above this

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/91.0.4472.124 Safari/537.36"
    )
}

# One chronological entry: optional "@" repeat mark, word, puzzle number
# (with optional a/b suffix), and a MM/DD/YY date.
ENTRY_RE = re.compile(
    r"@?\s*\b([A-Z]{5})\b\s*@?\s+\d{1,4}[a-z]?\s+\d{2}/\d{2}/\d{2}\b"
)


def fetch_chronological_words():
    response = requests.get(URL, headers=HEADERS, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")
    text = soup.get_text(separator="\n")

    # Restrict to the chronological section when its heading is present,
    # so the alphabetical list (word + number, no date) is not mixed in.
    # The date in every pattern match already excludes that list, but
    # slicing first keeps any stray dated text elsewhere out as well.
    idx = text.lower().rfind("chronological")
    if idx != -1:
        text = text[idx:]

    words = ENTRY_RE.findall(text)
    return words


def load_existing_words(path=HISTORY_PATH):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return [w.strip().upper() for row in rows for w in row if w.strip()]


def main():
    try:
        words = fetch_chronological_words()
    except Exception as e:
        print(f"エラーが発生しました: {e}")
        return 1

    unique_sorted = sorted(set(w.upper() for w in words))

    if len(unique_sorted) < MIN_WORDS:
        print(
            f"取得できた単語が少なすぎます ({len(unique_sorted)} 個)。"
            "サイトの構造が変わっている可能性があるため、"
            "history.csv は更新しませんでした。"
        )
        return 1

    existing = load_existing_words()
    if len(unique_sorted) < len(existing):
        print(
            f"新しいリスト ({len(unique_sorted)} 個) が既存の "
            f"history.csv ({len(existing)} 個) より少ないため、"
            "上書きしませんでした。"
        )
        return 1

    with open(HISTORY_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(unique_sorted)

    added = sorted(set(unique_sorted) - set(existing))
    print(
        f"成功: {len(unique_sorted)} 個の単語を history.csv に保存しました。"
        f" (新規 {len(added)} 個)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

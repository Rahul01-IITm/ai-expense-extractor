import sys
import os
import json
import re
from pypdf import PdfReader
from openai import OpenAI

if len(sys.argv) != 3:
    print("Usage: python main.py <pdf_file> <target_date>")
    sys.exit(1)

pdf_path = sys.argv[1]
target_date = sys.argv[2]

print("Reading PDF...")
reader = PdfReader(pdf_path)

pages_text = []
for page in reader.pages:
    pages_text.append(page.extract_text())

print("PDF text extracted.")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
)

conversion_rate = 80
total_rupees = 0
seen_entries = set()   # prevent duplicates

# Strict valid date patterns for 11 January
valid_patterns = [
    "11jan",
    "jan11",
    "january11",
    "11january"
]

for page_number, page_text in enumerate(pages_text):

    print(f"Processing page {page_number + 1}...")

    prompt = f"""
Extract ONLY expense entries where the date is EXACTLY 11th January.

Valid formats:
11Jan
Jan11
January 11
11JAN
11January

DO NOT include:
1Jan
21Jan
31Jan
11Feb
Any other date.

Return ONLY valid JSON in this format:
[
  {{
    "date": "...",
    "currency": "...",
    "amount": number
  }}
]

TEXT:
{page_text}
"""

    response = client.chat.completions.create(
        model="openai/gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=250
    )

    result_text = response.choices[0].message.content.strip()

    # Extract JSON safely (in case model adds text)
    json_match = re.search(r"\[.*\]", result_text, re.DOTALL)
    if not json_match:
        print("No valid JSON found on this page.")
        continue

    try:
        extracted_data = json.loads(json_match.group())
    except:
        print("JSON parsing failed for this page.")
        continue

    for entry in extracted_data:

        # Validate date strictly in Python also
        date_text = entry["date"].lower().replace(" ", "")

        if not any(pattern in date_text for pattern in valid_patterns):
            continue

        key = (entry["date"], entry["currency"], entry["amount"])

        # Avoid duplicates
        if key in seen_entries:
            continue

        seen_entries.add(key)

        amount = float(entry["amount"])
        currency = entry["currency"].lower()

        if currency in ["dollar", "dollars", "usd"]:
            amount *= conversion_rate

        total_rupees += amount

print("\nTotal Rupees spent on 11th January:")
print(round(total_rupees, 2))
# Shamba Shauri — AI-Powered Agricultural Advisory Agent

*"Shamba" (farm) and "shauri" (counsel/advice) - Swahili for "farm advice".*

A web application that behaves like an experienced agricultural extension
officer: a farmer describes their crop, soil, weather and what they're
observing, and Shamba Shauri diagnoses likely causes, explains its
reasoning, asks a follow-up question when the picture is genuinely
ambiguous, and gives season-long guidance on soil, irrigation, fertiliser
and harvesting - adjusted for the farmer's own county.

This is one of three independent applications in this assignment. It has its
own backend, frontend, dependencies and database, and runs completely on its
own.

## Why this is genuine decision support, not a CRUD dashboard

- **Rule-based expert system** (`backend/engine/diagnosis.py`): separate,
  hand-written diagnostic logic for each of the four supported crops (maize,
  beans, tomatoes, potatoes), because the diseases, pests and disorders that
  matter are genuinely different crop to crop. Every result is split into
  **direct observations** (things the farmer reported outright, like a
  weed) versus **possible/likely diagnoses** (inferred causes), per the
  assignment's explicit requirement to distinguish confirmed observations
  from inference.
- **Differential reasoning, not a single guess**: e.g. for maize, yellowing
  leaves can point to nitrogen deficiency, drought stress, waterlogging, or
  a viral infection depending on rainfall, irrigation, fertiliser history
  and the exact pattern of yellowing — the engine checks these signals and
  returns every plausible candidate with its own confidence level and
  reasoning, not just the first match.
- **Follow-up questions instead of guessing**: whenever the reported
  symptoms don't clearly point to one cause (e.g. leaf spots that could be
  early or late blight), the system adds a specific clarifying question
  rather than silently picking one.
- **Location-aware guidance** (`backend/engine/county_knowledge.py`): a
  reference covering 20 Kenyan counties' agro-ecological conditions means
  irrigation advice is emphasised very differently for semi-arid Kitui than
  for high-rainfall Nyandarua, per the assignment's requirement to not
  assume farming practice is identical everywhere.
- **Conversational assistant** (`backend/engine/chatbot.py`): a rule-based
  intent parser answers questions like "What's wrong with my crop?", "When
  should I harvest?" or "What about my area?" by reading the farmer's own
  latest assessment - never a generic response.

The reasoning engine (`backend/engine/`) has **zero dependency on Flask or
the database** - see `tests/test_engine.py`, which exercises it directly.

## Features

- Farmer registration and login (phone number + password)
- New field assessment: crop selection with a crop-specific symptom
  checklist, soil type/condition, rainfall, temperature, irrigation,
  fertiliser history, planting date, free-text notes
- Diagnosis dashboard: direct observations, ranked possible diagnoses with
  confidence levels and explained reasoning, clarifying questions, a
  qualitative yield outlook, and an estimated harvest window from the
  planting date
- Proactive guidance on soil preparation, irrigation, fertiliser and
  harvesting - shown even when no symptoms are reported
- Assessment history (a farmer can have multiple past assessments, e.g. for
  different crops or fields, and revisit any of them)
- Downloadable PDF farm advisory report
- Interactive advisor chatbot with suggested starter questions
- Realistic seeded demo farmers covering all four crops
- Server-side input validation with clear error messages throughout

## Project structure

```
agricultural-advisory-agent/
├── backend/
│   ├── app.py                  Flask routes and application factory
│   ├── config.py
│   ├── database.py             SQLite connection handling and schema
│   ├── seed_data.py            Demo farmers + sample assessments
│   ├── reports.py              PDF report generation (ReportLab)
│   └── engine/
│       ├── crop_knowledge.py       Maturity windows, growth stages, symptom checklists
│       ├── county_knowledge.py     Kenyan county agro-ecological reference
│       ├── diagnosis.py            Per-crop rule-based diagnostic engine
│       ├── guidance.py             Soil/irrigation/fertiliser/harvest guidance
│       └── chatbot.py              Conversational farming assistant
├── frontend/
│   ├── templates/               Jinja2 HTML pages
│   └── static/css, static/js
├── tests/
│   └── test_engine.py           Standalone tests for the reasoning engine
├── instance/                     (SQLite database is created here at runtime)
├── run.py
├── requirements.txt
└── README.md
```

## Installation and running

Requires **Python 3.9+**.

```bash
cd agricultural-advisory-agent

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

python run.py
```

Then open **http://127.0.0.1:5002** in your browser. The database and three
demo farmers are created automatically on first run.

### Running the automated tests

```bash
python -m unittest discover -s tests -v
```

25 tests cover crop knowledge, county lookup, all four crops' diagnostic
rules, yield outlook scoring, guidance generation, and the chatbot.

## Demo accounts

Password for every demo account: **`demo123`**.

| Phone number | Name | Scenario |
|---|---|---|
| `0712345601` | Samuel Kiprono | Maize in Trans Nzoia; yellowing + stunted growth, poor rainfall, no fertiliser - triggers both nitrogen deficiency and drought-stress candidates, showing the engine present multiple plausible causes rather than one guess |
| `0712345602` | Grace Wambui | Tomatoes in Nyeri; rapid leaf collapse in cool, wet weather - triggers an urgent "likely" late blight diagnosis |
| `0712345603` | Daniel Mutua | Nyandarua; **two** assessments on file (beans with waterlogging/root rot, and potatoes with late blight) - demonstrates assessment history and multi-crop farming |

## Example questions to ask the advisor chatbot

- "What's wrong with my crop?"
- "Why are my leaves yellow?"
- "Is this a pest or a disease?"
- "When should I harvest?"
- "How much fertiliser do I need?"
- "Should I irrigate?"
- "Is my yield outlook good?"
- "What about my area?"

## Design notes

- **SQLite** via the standard library (no ORM) - only Flask and ReportLab
  are third-party dependencies.
- **Yield outlook is deliberately qualitative** (Good/Moderate/Poor with
  named reasons), never a numeric kilograms-per-acre figure, since a
  rule-based system cannot honestly support that level of precision.
- **County data is a representative sample, not exhaustive.** A county not
  in `county_knowledge.py` gets an honest "no specific data" response
  rather than a fabricated profile.
- Symptom checklists are **crop-specific** because the same free-text
  symptom can mean different things on different crops; a fixed checklist
  per crop keeps the diagnostic rules precise and auditable.

## Troubleshooting

- **Port already in use**: `PORT=5050 python run.py`.
- **Symptom checklist doesn't change when you pick a crop**: ensure
  JavaScript is enabled; the checklist swap is client-side for a snappier
  form, with server-side validation as a fallback regardless.
- **Charts/fonts look plain**: Google Fonts needs an internet connection in
  the browser (not on the server).

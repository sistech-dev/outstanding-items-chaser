# Outstanding Items Chaser

A Streamlit application that tracks overdue construction
project items and generates follow-up email drafts.

## Features

- Excel file upload
- Overdue item tracking
- Project and person summaries
- Friendly, firm and escalation reminders
- Editable email drafts
- Manual approval workflow
- Contact validation
- Mark items as received
- Export updated Excel

## Requirements

- Python 3.11+
- Streamlit
- Pandas
- OpenPyXL

## Installation

Create a virtual environment:

python -m venv venv

Activate it on Windows:

.\venv\Scripts\Activate.ps1

Install dependencies:

python -m pip install -r requirements.txt

## Run

python -m streamlit run app.py

Open http://localhost:8501

Upload the provided sample Excel workbook.

## Safety

The application generates drafts only.
It does not send emails automatically.

## AI Tools

AI assistance was used for code development and email drafting logic.
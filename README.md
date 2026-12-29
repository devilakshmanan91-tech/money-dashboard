# Money dashboard

Income and expenses from a made-up bank account and credit card.

## Run
Needs Python 3.8+. Nothing to install and no build step. From a clean clone:

    python3 app.py

Open http://localhost:8000. Stop with Control + C. For development, edit and restart.

## Features
Totals, monthly and category charts, period and account filters, search, pages, category correction that stays, reload without duplicates, phone layout.

## Stack
Python standard library, SQLite, plain HTML, CSS and JavaScript.

## Structure
- `app.py`: import, categories, API
- `static/index.html`: dashboard
- `data/`: the two made-up files

Screen recording: https://we.tl/t-kM2YLWo3Od5o5OrC

Run tests: python3 test_app.py

Live demo: https://money-dashboard-0aoi.onrender.com
(Free hosting: first load can take a minute; category changes reset.)

Live demo: https://money-dashboard-0aoi.onrender.com
(Free hosting: first load can take a minute; category changes reset.)

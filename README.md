# Student Job Shift Tracker

A command-line tool in Python to track student job employers and shifts in a SQLite database, view monthly hours and earnings, and export timesheets to CSV.

## Setup

1. Create a virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   

2. Create your local settings file from the example:

PowerShell
copy settings.example.json settings.json
The SQLite database (shifts.db by default) is created automatically in the project root when you run the application.

3. Usage
Run the application from the project folder:

4. PowerShell
python main.py

5. Running tests
Run the tests with python -m pytest, from the project folder:

6. PowerShell
python -m pytest
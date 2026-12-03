# Library Management System — ADBMS Capstone

## Selected project
Project 4 from the supplied ADBMS capstone list: **Library Management System**.

## Technology
- Python + Streamlit: user interface
- MySQL 8.0+: main relational database
- MongoDB: book reviews (document database)
- Pandas: report tables

## Features
- Book catalogue, author/publisher/category relationships
- Member registration
- Book issue and return
- Automatic stock update using a transaction
- Fine calculation at ₹2 per overdue day
- Popular book, overdue loan and monthly fine reports
- MongoDB review storage
- SQL indexes and EXPLAIN performance demonstration

## Setup (Windows)
1. Install MySQL Community Server 8.0+ and MySQL Workbench.
2. Open MySQL Workbench, connect to your local server, open `schema.sql`, and execute the whole script.
3. (Optional but required for the MongoDB demo) Install MongoDB Community Server and start the MongoDB service. Open `mongosh` and execute `mongodb_demo.js`.
4. Install Python 3.10 or newer.
5. Open Command Prompt in this project folder:
   ```
   py -m venv .venv
   .venv\\Scripts\\activate
   py -m pip install -r requirements.txt
   ```
6. Start the app:
   ```
   streamlit run app.py
   ```
7. In the app sidebar, enter MySQL host (`localhost`), port (`3306`), username (`root`) and your MySQL password. Database name is `library_management`.
8. For MongoDB, keep the default URI if MongoDB is running locally. If using MongoDB Atlas, paste your connection URI in the sidebar.

## Important
- The SQL script drops and recreates project tables to provide a clean demo. Back up any existing database with the same name first.
- The sample dataset is fictional.
- The app does not process real payments or real personal information.
- Fine policy is ₹2 per overdue day for demonstration only.
- MongoDB is optional for the MySQL parts of the app, but show it during evaluation to satisfy the ADBMS requirement.

## Database design
`AUTHOR`, `PUBLISHER`, and `CATEGORY` each have a one-to-many relationship with `BOOK`.
`MEMBER` and `BOOK` each have a one-to-many relationship with `ISSUE_RECORD`.
`ISSUE_RECORD` has an optional one-to-one `FINE` record.
Book stock is reduced on issue and increased on return.

## Index performance experiment
Run in MySQL Workbench:
```
EXPLAIN ANALYZE SELECT * FROM book WHERE isbn='9780132350884';
DROP INDEX idx_book_title ON book;
EXPLAIN ANALYZE SELECT * FROM book WHERE title LIKE 'Clean%';
CREATE INDEX idx_book_title ON book(title);
EXPLAIN ANALYZE SELECT * FROM book WHERE title LIKE 'Clean%';
```
Capture actual plan and execution time before and after. For a meaningful comparison, use a larger dataset (at least several thousand book rows) and repeat the query several times. The five-row sample is too small to show a reliable speed-up. Do not invent benchmark timings in the report.

## Troubleshooting
- `Access denied`: check username/password in the sidebar and MySQL user privileges.
- `Unknown database`: execute `schema.sql`.
- MongoDB warning: start MongoDB service or configure a valid Atlas URI.
- `streamlit is not recognized`: activate the virtual environment and run `py -m streamlit run app.py`.

## Demo flow
1. Show dashboard counts.
2. Search the catalogue and add a sample book.
3. Register a member.
4. Issue a book and show available copies decrease.
5. Return it and show stock restored and fine generated if overdue.
6. Save a review in MongoDB.
7. Show popular/overdue reports and EXPLAIN output.

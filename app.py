import streamlit as st
import mysql.connector
from mysql.connector import Error
from pymongo import MongoClient
from datetime import date, timedelta
import pandas as pd
import os

st.set_page_config(page_title="Library Management System", page_icon="📚", layout="wide")

st.markdown("""
<style>
.main {background-color:#f7f8fc;}
.block-container {padding-top:1.6rem;}
[data-testid="stMetric"] {background:white;padding:14px;border-radius:12px;border:1px solid #e7eaf2;}
</style>
""", unsafe_allow_html=True)

st.title("📚 Library Management System")
st.caption("ADBMS Capstone Project | MySQL + MongoDB | Python & Streamlit")

with st.sidebar:
    st.header("Database connection")
    st.caption("Set credentials in the fields below or use environment variables.")
    host = st.text_input("MySQL host", os.getenv("MYSQL_HOST","localhost"))
    port = st.number_input("MySQL port", min_value=1, max_value=65535, value=int(os.getenv("MYSQL_PORT","3306")))
    user = st.text_input("MySQL username", os.getenv("MYSQL_USER","root"))
    password = st.text_input("MySQL password", os.getenv("MYSQL_PASSWORD",""), type="password")
    dbname = st.text_input("Database name", os.getenv("MYSQL_DATABASE","library_management"))
    mongo_uri = st.text_input("MongoDB URI (optional)", os.getenv("MONGODB_URI","mongodb://localhost:27017"), type="password")
    st.caption("Run `schema.sql` in MySQL Workbench before using the app.")

def get_conn():
    return mysql.connector.connect(host=host, port=int(port), user=user, password=password, database=dbname)

def run_query(sql, params=None, fetch=True):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params or ())
    rows = cur.fetchall() if fetch else None
    conn.commit()
    cur.close()
    conn.close()
    return rows

def mongo_collection():
    if not mongo_uri:
        return None
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=1800)
    client.admin.command("ping")
    return client["library_management"]["book_reviews"]

def safe_df(rows):
    return pd.DataFrame(rows) if rows else pd.DataFrame()

try:
    test = get_conn()
    test.close()
    mysql_ok = True
except Exception as e:
    mysql_ok = False
    mysql_error = str(e)

if not mysql_ok:
    st.error("Cannot connect to MySQL. Start MySQL, run schema.sql, and verify the connection details in the sidebar.")
    st.code(mysql_error)
    st.stop()

try:
    total_books = run_query("SELECT COUNT(*) AS n FROM book")[0]["n"]
    available = run_query("SELECT COALESCE(SUM(available_copies),0) AS n FROM book")[0]["n"]
    members = run_query("SELECT COUNT(*) AS n FROM member")[0]["n"]
    active_loans = run_query("SELECT COUNT(*) AS n FROM issue_record WHERE status='ISSUED'")[0]["n"]
except Exception as e:
    st.error("Database schema is missing or incomplete. Please execute schema.sql.")
    st.exception(e)
    st.stop()

m1,m2,m3,m4 = st.columns(4)
m1.metric("Book titles", total_books)
m2.metric("Available copies", available)
m3.metric("Registered members", members)
m4.metric("Books currently issued", active_loans)

pages = ["Dashboard","Books & Authors","Members","Issue a Book","Return a Book","Fines & Reports","MongoDB Book Reviews","Index Performance"]
page = st.sidebar.radio("Navigation", pages)

if page == "Dashboard":
    c1,c2 = st.columns(2)
    with c1:
        st.subheader("Recently added books")
        st.dataframe(safe_df(run_query("""SELECT b.book_id,b.title,a.author_name,c.category_name,b.isbn,b.available_copies
            FROM book b JOIN author a ON b.author_id=a.author_id
            JOIN category c ON b.category_id=c.category_id ORDER BY b.book_id DESC LIMIT 8""")), use_container_width=True)
    with c2:
        st.subheader("Current overdue loans")
        st.dataframe(safe_df(run_query("""SELECT i.issue_id,m.full_name,b.title,i.due_date,
            DATEDIFF(CURDATE(),i.due_date)*2 AS estimated_fine
            FROM issue_record i JOIN member m ON i.member_id=m.member_id
            JOIN book b ON i.book_id=b.book_id
            WHERE i.status='ISSUED' AND i.due_date<CURDATE() ORDER BY i.due_date""")), use_container_width=True)
    st.info("Fine policy used in this demo: ₹2 per day after the due date. This rate can be changed in the return logic.")

elif page == "Books & Authors":
    st.subheader("Book catalogue")
    st.dataframe(safe_df(run_query("""SELECT b.book_id,b.title,a.author_name,p.publisher_name,
        c.category_name,b.isbn,b.published_year,b.total_copies,b.available_copies
        FROM book b JOIN author a ON b.author_id=a.author_id
        JOIN publisher p ON b.publisher_id=p.publisher_id
        JOIN category c ON b.category_id=c.category_id ORDER BY b.title""")), use_container_width=True)
    st.divider()
    st.subheader("Search books")
    term = st.text_input("Enter title, author or ISBN")
    if st.button("Search"):
        rows = run_query("""SELECT b.book_id,b.title,a.author_name,b.isbn,b.available_copies
            FROM book b JOIN author a ON b.author_id=a.author_id
            WHERE b.title LIKE %s OR a.author_name LIKE %s OR b.isbn LIKE %s""",
            (f"%{term}%",f"%{term}%",f"%{term}%"))
        st.dataframe(safe_df(rows), use_container_width=True)
    st.divider()
    st.subheader("Add a book")
    with st.form("add_book"):
        title = st.text_input("Book title")
        isbn = st.text_input("ISBN")
        author_name = st.text_input("Author name")
        publisher_name = st.text_input("Publisher name")
        category_name = st.text_input("Category")
        year = st.number_input("Published year", min_value=1000, max_value=2100, value=2024)
        copies = st.number_input("Total copies", min_value=1, value=1)
        submitted = st.form_submit_button("Add book")
    if submitted:
        if not all([title, isbn, author_name, publisher_name, category_name]):
            st.warning("Please fill in all fields.")
        else:
            conn=get_conn(); cur=conn.cursor()
            try:
                for table,col,val in [("author","author_name",author_name),("publisher","publisher_name",publisher_name),("category","category_name",category_name)]:
                    cur.execute(f"INSERT INTO {table} ({col}) VALUES (%s) ON DUPLICATE KEY UPDATE {col}=VALUES({col})",(val,))
                cur.execute("SELECT author_id FROM author WHERE author_name=%s",(author_name,)); aid=cur.fetchone()[0]
                cur.execute("SELECT publisher_id FROM publisher WHERE publisher_name=%s",(publisher_name,)); pid=cur.fetchone()[0]
                cur.execute("SELECT category_id FROM category WHERE category_name=%s",(category_name,)); cid=cur.fetchone()[0]
                cur.execute("""INSERT INTO book(title,isbn,author_id,publisher_id,category_id,published_year,total_copies,available_copies)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",(title,isbn,aid,pid,cid,int(year),int(copies),int(copies)))
                conn.commit(); st.success("Book added successfully.")
            except Error as e:
                conn.rollback(); st.error(str(e))
            finally:
                cur.close(); conn.close()

elif page == "Members":
    st.subheader("Registered members")
    st.dataframe(safe_df(run_query("SELECT member_id,full_name,email,phone,join_date,status FROM member ORDER BY member_id DESC")), use_container_width=True)
    st.divider()
    st.subheader("Register a member")
    with st.form("add_member"):
        name=st.text_input("Full name")
        email=st.text_input("Email")
        phone=st.text_input("Phone")
        address=st.text_area("Address")
        submit=st.form_submit_button("Register member")
    if submit:
        try:
            run_query("INSERT INTO member(full_name,email,phone,address) VALUES(%s,%s,%s,%s)",(name,email,phone,address),fetch=False)
            st.success("Member registered.")
        except Error as e: st.error(str(e))

elif page == "Issue a Book":
    st.subheader("Issue a book")
    mems=run_query("SELECT member_id,full_name FROM member WHERE status='ACTIVE' ORDER BY full_name")
    books=run_query("SELECT book_id,title,available_copies FROM book WHERE available_copies>0 ORDER BY title")
    if mems and books:
        with st.form("issue"):
            mid=st.selectbox("Member",mems,format_func=lambda x:f'{x["full_name"]} (ID {x["member_id"]})')
            bid=st.selectbox("Book",books,format_func=lambda x:f'{x["title"]} — {x["available_copies"]} available')
            days=st.number_input("Loan period (days)",min_value=1,max_value=60,value=14)
            submit=st.form_submit_button("Issue book")
        if submit:
            conn=get_conn(); cur=conn.cursor()
            try:
                cur.execute("SELECT available_copies FROM book WHERE book_id=%s FOR UPDATE",(bid["book_id"],))
                count=cur.fetchone()[0]
                if count<1: raise ValueError("No copies available.")
                cur.execute("INSERT INTO issue_record(member_id,book_id,issue_date,due_date,status) VALUES(%s,%s,CURDATE(),DATE_ADD(CURDATE(),INTERVAL %s DAY),'ISSUED')",(mid["member_id"],bid["book_id"],int(days)))
                cur.execute("UPDATE book SET available_copies=available_copies-1 WHERE book_id=%s",(bid["book_id"],))
                conn.commit(); st.success("Book issued successfully.")
            except Exception as e: conn.rollback(); st.error(str(e))
            finally: cur.close(); conn.close()
    else: st.warning("Add an active member and an available book first.")

elif page == "Return a Book":
    st.subheader("Return an issued book")
    loans=run_query("""SELECT i.issue_id,m.full_name,b.title,i.issue_date,i.due_date
        FROM issue_record i JOIN member m ON i.member_id=m.member_id
        JOIN book b ON i.book_id=b.book_id WHERE i.status='ISSUED' ORDER BY i.due_date""")
    if loans:
        with st.form("return"):
            loan=st.selectbox("Select issued loan",loans,format_func=lambda x:f'#{x["issue_id"]} | {x["full_name"]} | {x["title"]} | due {x["due_date"]}')
            submit=st.form_submit_button("Process return")
        if submit:
            conn=get_conn(); cur=conn.cursor()
            try:
                cur.execute("SELECT book_id,due_date FROM issue_record WHERE issue_id=%s AND status='ISSUED' FOR UPDATE",(loan["issue_id"],))
                book_id,due=cur.fetchone()
                returned=date.today()
                late=max(0,(returned-due).days)
                fine=late*2
                cur.execute("UPDATE issue_record SET return_date=%s,status='RETURNED' WHERE issue_id=%s",(returned,loan["issue_id"]))
                cur.execute("UPDATE book SET available_copies=available_copies+1 WHERE book_id=%s",(book_id,))
                if fine>0:
                    cur.execute("INSERT INTO fine(issue_id,amount,paid_status) VALUES(%s,%s,'UNPAID')",(loan["issue_id"],fine))
                conn.commit()
                st.success(f"Book returned. Late days: {late}. Fine: ₹{fine}.")
            except Exception as e: conn.rollback(); st.error(str(e))
            finally: cur.close(); conn.close()
    else: st.info("There are no currently issued books.")

elif page == "Fines & Reports":
    st.subheader("Fine records")
    st.dataframe(safe_df(run_query("""SELECT f.fine_id,i.issue_id,m.full_name,b.title,f.amount,f.paid_status,f.created_at
        FROM fine f JOIN issue_record i ON f.issue_id=i.issue_id
        JOIN member m ON i.member_id=m.member_id JOIN book b ON i.book_id=b.book_id ORDER BY f.created_at DESC""")), use_container_width=True)
    st.divider()
    a,b=st.columns(2)
    with a:
        st.subheader("Popular books")
        st.dataframe(safe_df(run_query("""SELECT b.title,COUNT(i.issue_id) AS times_issued
            FROM book b LEFT JOIN issue_record i ON b.book_id=i.book_id
            GROUP BY b.book_id,b.title ORDER BY times_issued DESC LIMIT 10""")),use_container_width=True)
    with b:
        st.subheader("Overdue books")
        st.dataframe(safe_df(run_query("""SELECT i.issue_id,m.full_name,b.title,i.due_date,
            DATEDIFF(CURDATE(),i.due_date) AS overdue_days
            FROM issue_record i JOIN member m ON i.member_id=m.member_id
            JOIN book b ON i.book_id=b.book_id
            WHERE i.status='ISSUED' AND i.due_date<CURDATE() ORDER BY overdue_days DESC""")),use_container_width=True)
    st.subheader("Monthly fine summary")
    st.dataframe(safe_df(run_query("""SELECT DATE_FORMAT(created_at,'%Y-%m') AS month,
        COUNT(*) AS fine_count,SUM(amount) AS total_fines
        FROM fine GROUP BY DATE_FORMAT(created_at,'%Y-%m') ORDER BY month DESC""")),use_container_width=True)

elif page == "MongoDB Book Reviews":
    st.subheader("Book reviews stored in MongoDB")
    st.caption("This demonstrates the document database requirement. Reviews are separate from the relational transactions.")
    try:
        col=mongo_collection()
        if col is None: raise RuntimeError("No MongoDB URI configured.")
        books=run_query("SELECT book_id,title FROM book ORDER BY title")
        if books:
            with st.form("review"):
                book=st.selectbox("Book",books,format_func=lambda x:x["title"])
                reviewer=st.text_input("Reviewer name")
                rating=st.slider("Rating",1,5,5)
                review=st.text_area("Review")
                submit=st.form_submit_button("Save review to MongoDB")
            if submit:
                col.insert_one({"book_id":book["book_id"],"book_title":book["title"],"reviewer":reviewer,
                    "rating":int(rating),"review":review,"created_on":date.today().isoformat()})
                st.success("Review saved in MongoDB.")
        st.divider()
        st.subheader("Recent reviews")
        docs=list(col.find({},{"_id":0}).sort("_id",-1).limit(30))
        st.dataframe(pd.DataFrame(docs) if docs else pd.DataFrame(),use_container_width=True)
    except Exception as e:
        st.warning("MongoDB is not reachable. Start MongoDB locally or configure MONGODB_URI. The MySQL modules will continue to work.")
        st.code(str(e))

elif page == "Index Performance":
    st.subheader("Indexing and query performance")
    st.write("The SQL script creates indexes on book title, ISBN, author and issue lookup columns.")
    st.warning("Run this test on your own MySQL installation. Results depend on data volume, cache and hardware; do not copy sample timings as measured results.")
    if st.button("Run EXPLAIN for indexed book search"):
        rows=run_query("EXPLAIN SELECT * FROM book WHERE title LIKE 'Data%'")
        st.dataframe(safe_df(rows),use_container_width=True)
    if st.button("Run EXPLAIN for member loan history"):
        rows=run_query("""EXPLAIN SELECT * FROM issue_record WHERE member_id=1 ORDER BY issue_date DESC""")
        st.dataframe(safe_df(rows),use_container_width=True)
    st.code("""-- Compare before/after adding indexes (execute in MySQL Workbench)
EXPLAIN ANALYZE SELECT * FROM book WHERE isbn='9780132350884';
DROP INDEX idx_book_isbn ON book;
EXPLAIN ANALYZE SELECT * FROM book WHERE isbn='9780132350884';
CREATE INDEX idx_book_isbn ON book(isbn);
EXPLAIN ANALYZE SELECT * FROM book WHERE isbn='9780132350884';""", language="sql")
    st.caption("Record the actual execution time and access type from your MySQL version for the report.")

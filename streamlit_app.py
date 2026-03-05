import streamlit as st
import pandas as pd
from datetime import date, timedelta
from db import init_db, get_conn, table_exists, DB_PATH

FINE_PER_DAY = 2.0


def to_df(rows):
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([dict(r) for r in rows])


def refresh():
    st.rerun()


st.set_page_config(page_title="Library Management System", layout="wide")
st.title("📚 Library Management System (SQLite + Streamlit)")

# Auto-init DB (beginner-safe)
conn_check = get_conn()
try:
    if not table_exists(conn_check, "Books"):
        init_db()
finally:
    conn_check.close()

with st.sidebar:
    st.header("Setup")
    st.caption(f"DB: {DB_PATH}")
    if st.button("Re-Initialize DB (Create tables + Seed)"):
        init_db()
        st.success("DB جاهزة ✅")
        refresh()

conn = get_conn()

# -------- Helpers to load dropdown data ----------
def load_categories():
    rows = conn.execute("SELECT CategoryID, CategoryName FROM Categories ORDER BY CategoryName;").fetchall()
    return [(r["CategoryID"], r["CategoryName"]) for r in rows]

def load_members():
    rows = conn.execute("SELECT MemberID, Name FROM Members ORDER BY Name;").fetchall()
    return [(r["MemberID"], r["Name"]) for r in rows]

def load_books_all():
    rows = conn.execute("SELECT BookID, Title, Status FROM Books ORDER BY Title;").fetchall()
    return [(r["BookID"], f"{r['Title']} ({r['Status']})") for r in rows]

def load_books_available():
    rows = conn.execute("SELECT BookID, Title FROM Books WHERE Status='Available' ORDER BY Title;").fetchall()
    return [(r["BookID"], r["Title"]) for r in rows]

def load_active_loans():
    rows = conn.execute("""
        SELECT l.LoanID, b.Title AS BookTitle, m.Name AS MemberName
        FROM Loans l
        JOIN Books b ON b.BookID = l.BookID
        JOIN Members m ON m.MemberID = l.MemberID
        WHERE l.ReturnDate IS NULL
        ORDER BY l.LoanID DESC;
    """).fetchall()
    return [(r["LoanID"], f"Loan #{r['LoanID']} | {r['MemberName']} | {r['BookTitle']}") for r in rows]


# -------- Tabs ----------
tabs = st.tabs([
    "Dashboard (Required)",
    "Members (CRUD)",
    "Categories (CRUD)",
    "Books (CRUD)",
    "Loans (Borrow/Return)",
    "Payments"
])

# ===================== Dashboard (Required) =====================
with tabs[0]:
    c1, c2, c3 = st.columns(3)

    # Requirement 1
    with c1:
        st.subheader("Available Books")
        rows = conn.execute("""
            SELECT b.BookID, b.Title, b.Author, b.Genre, b.PublishedYear, c.CategoryName
            FROM Books b
            JOIN Categories c ON c.CategoryID = b.CategoryID
            WHERE b.Status = 'Available'
            ORDER BY b.BookID;
        """).fetchall()
        st.dataframe(to_df(rows), use_container_width=True)

    # Requirement 2
    with c2:
        st.subheader("Loans Details")
        rows = conn.execute("""
            SELECT
              l.LoanID,
              m.Name AS MemberName,
              b.Title AS BookTitle,
              l.LoanDate, l.DueDate, COALESCE(l.ReturnDate,'') AS ReturnDate
            FROM Loans l
            JOIN Members m ON m.MemberID = l.MemberID
            JOIN Books b ON b.BookID = l.BookID
            ORDER BY l.LoanID DESC;
        """).fetchall()
        st.dataframe(to_df(rows), use_container_width=True)

    # Requirement 3
    with c3:
        st.subheader("Total Payments")
        row = conn.execute("SELECT COALESCE(SUM(Amount),0) AS Total FROM Payments;").fetchone()
        st.metric("Total", f"{row['Total']:.2f}")

# ===================== Members CRUD =====================
with tabs[1]:
    st.subheader("Members")

    with st.expander("➕ Add Member", expanded=False):
        name = st.text_input("Name", key="m_name")
        email = st.text_input("Email", key="m_email")
        phone = st.text_input("Phone", key="m_phone")
        mtype = st.selectbox("MembershipType", ["Normal", "Premium"], key="m_type")
        join_date = st.date_input("JoinDate", value=date.today(), key="m_join")

        if st.button("Add Member"):
            if not name.strip():
                st.error("Name required")
            else:
                conn.execute("""
                    INSERT INTO Members(Name, Email, Phone, JoinDate, MembershipType)
                    VALUES(?,?,?,?,?);
                """, (name.strip(), email.strip() or None, phone.strip() or None, join_date.isoformat(), mtype))
                conn.commit()
                st.success("Member added ✅")
                refresh()

    st.markdown("### ✏️ Update / 🗑️ Delete Member")
    members = load_members()
    if not members:
        st.info("No members yet.")
    else:
        mid = st.selectbox("Select Member", [m[0] for m in members], format_func=lambda x: dict(members)[x])
        row = conn.execute("SELECT * FROM Members WHERE MemberID=?;", (mid,)).fetchone()

        new_name = st.text_input("Name", value=row["Name"], key="mu_name")
        new_email = st.text_input("Email", value=row["Email"] or "", key="mu_email")
        new_phone = st.text_input("Phone", value=row["Phone"] or "", key="mu_phone")
        new_type = st.selectbox("MembershipType", ["Normal", "Premium"], index=0 if row["MembershipType"]=="Normal" else 1, key="mu_type")
        new_join = st.text_input("JoinDate (YYYY-MM-DD)", value=row["JoinDate"], key="mu_join")

        colA, colB = st.columns(2)
        with colA:
            if st.button("Update Member"):
                conn.execute("""
                    UPDATE Members
                    SET Name=?, Email=?, Phone=?, JoinDate=?, MembershipType=?
                    WHERE MemberID=?;
                """, (new_name.strip(), new_email.strip() or None, new_phone.strip() or None, new_join.strip(), new_type, mid))
                conn.commit()
                st.success("Updated ✅")
                refresh()

        with colB:
            if st.button("Delete Member"):
                try:
                    conn.execute("DELETE FROM Members WHERE MemberID=?;", (mid,))
                    conn.commit()
                    st.success("Deleted ✅")
                    refresh()
                except Exception as e:
                    st.error(f"Cannot delete (maybe has loans). Error: {e}")

# ===================== Categories CRUD =====================
with tabs[2]:
    st.subheader("Categories")

    with st.expander("➕ Add Category", expanded=False):
        cname = st.text_input("CategoryName", key="c_name")
        if st.button("Add Category"):
            if not cname.strip():
                st.error("CategoryName required")
            else:
                try:
                    conn.execute("INSERT INTO Categories(CategoryName) VALUES(?);", (cname.strip(),))
                    conn.commit()
                    st.success("Category added ✅")
                    refresh()
                except Exception as e:
                    st.error(f"Error: {e}")

    cats = load_categories()
    if not cats:
        st.info("No categories yet.")
    else:
        cid = st.selectbox("Select Category", [c[0] for c in cats], format_func=lambda x: dict(cats)[x])
        row = conn.execute("SELECT * FROM Categories WHERE CategoryID=?;", (cid,)).fetchone()
        new_name = st.text_input("New CategoryName", value=row["CategoryName"], key="c_new")
        colA, colB = st.columns(2)

        with colA:
            if st.button("Update Category"):
                try:
                    conn.execute("UPDATE Categories SET CategoryName=? WHERE CategoryID=?;", (new_name.strip(), cid))
                    conn.commit()
                    st.success("Updated ✅")
                    refresh()
                except Exception as e:
                    st.error(f"Error: {e}")

        with colB:
            if st.button("Delete Category"):
                try:
                    conn.execute("DELETE FROM Categories WHERE CategoryID=?;", (cid,))
                    conn.commit()
                    st.success("Deleted ✅")
                    refresh()
                except Exception as e:
                    st.error(f"Cannot delete (maybe books use it). Error: {e}")

# ===================== Books CRUD =====================
with tabs[3]:
    st.subheader("Books")

    cats = load_categories()
    if not cats:
        st.warning("Add at least 1 category first.")
    else:
        with st.expander("➕ Add Book", expanded=False):
            title = st.text_input("Title", key="b_title")
            author = st.text_input("Author", key="b_author")
            genre = st.text_input("Genre", key="b_genre")
            year = st.number_input("PublishedYear", min_value=0, max_value=3000, value=2020, step=1, key="b_year")
            cat_id = st.selectbox("Category", [c[0] for c in cats], format_func=lambda x: dict(cats)[x], key="b_cat")
            status = st.selectbox("Status", ["Available", "Borrowed"], key="b_status")

            if st.button("Add Book"):
                if not title.strip() or not author.strip():
                    st.error("Title and Author are required.")
                else:
                    conn.execute("""
                        INSERT INTO Books(Title, Author, Genre, PublishedYear, CategoryID, Status)
                        VALUES(?,?,?,?,?,?);
                    """, (title.strip(), author.strip(), genre.strip() or None, int(year), int(cat_id), status))
                    conn.commit()
                    st.success("Book added ✅")
                    refresh()

        st.markdown("### ✏️ Update / 🗑️ Delete Book")
        books = conn.execute("""
            SELECT b.BookID, b.Title, b.Author, b.Genre, b.PublishedYear, b.Status, c.CategoryName
            FROM Books b
            JOIN Categories c ON c.CategoryID = b.CategoryID
            ORDER BY b.BookID;
        """).fetchall()
        st.dataframe(to_df(books), use_container_width=True)

        all_books = load_books_all()
        bid = st.selectbox("Select Book", [b[0] for b in all_books], format_func=lambda x: dict(all_books)[x])
        row = conn.execute("SELECT * FROM Books WHERE BookID=?;", (bid,)).fetchone()

        new_title = st.text_input("Title", value=row["Title"], key="bu_title")
        new_author = st.text_input("Author", value=row["Author"], key="bu_author")
        new_genre = st.text_input("Genre", value=row["Genre"] or "", key="bu_genre")
        new_year = st.number_input("PublishedYear", min_value=0, max_value=3000, value=int(row["PublishedYear"] or 0), step=1, key="bu_year")
        new_cat = st.selectbox("Category", [c[0] for c in cats], format_func=lambda x: dict(cats)[x],
                               index=[c[0] for c in cats].index(row["CategoryID"]), key="bu_cat")
        new_status = st.selectbox("Status", ["Available", "Borrowed"],
                                  index=0 if row["Status"] == "Available" else 1, key="bu_status")

        colA, colB = st.columns(2)
        with colA:
            if st.button("Update Book"):
                conn.execute("""
                    UPDATE Books
                    SET Title=?, Author=?, Genre=?, PublishedYear=?, CategoryID=?, Status=?
                    WHERE BookID=?;
                """, (new_title.strip(), new_author.strip(), new_genre.strip() or None, int(new_year), int(new_cat), new_status, bid))
                conn.commit()
                st.success("Updated ✅")
                refresh()

        with colB:
            if st.button("Delete Book"):
                try:
                    conn.execute("DELETE FROM Books WHERE BookID=?;", (bid,))
                    conn.commit()
                    st.success("Deleted ✅")
                    refresh()
                except Exception as e:
                    st.error(f"Cannot delete (maybe in loans). Error: {e}")

# ===================== Loans Borrow/Return =====================
with tabs[4]:
    st.subheader("Loans (Borrow / Return)")

    st.markdown("## ➕ Borrow a book")
    members = load_members()
    available_books = load_books_available()

    if not members:
        st.warning("No members. Add members first.")
    elif not available_books:
        st.info("No available books right now.")
    else:
        member_id = st.selectbox("Member", [m[0] for m in members], format_func=lambda x: dict(members)[x])
        book_id = st.selectbox("Book (Available)", [b[0] for b in available_books], format_func=lambda x: dict(available_books)[x])
        days = st.number_input("Days", min_value=1, value=7, step=1)

        if st.button("Borrow Now"):
            loan_date = date.today()
            due_date = loan_date + timedelta(days=int(days))

            conn.execute("""
                INSERT INTO Loans(MemberID, BookID, LoanDate, DueDate, ReturnDate)
                VALUES(?,?,?,?,NULL);
            """, (int(member_id), int(book_id), loan_date.isoformat(), due_date.isoformat()))
            conn.execute("UPDATE Books SET Status='Borrowed' WHERE BookID=?;", (int(book_id),))
            conn.commit()
            st.success("Borrowed ✅")
            refresh()

    st.markdown("## ↩️ Return a book")
    active_loans = load_active_loans()
    if not active_loans:
        st.info("No active loans.")
    else:
        loan_id = st.selectbox("Active Loan", [l[0] for l in active_loans], format_func=lambda x: dict(active_loans)[x])

        if st.button("Return Now"):
            loan = conn.execute("SELECT * FROM Loans WHERE LoanID=?;", (int(loan_id),)).fetchone()
            return_date = date.today()

            # Update loan return date
            conn.execute("UPDATE Loans SET ReturnDate=? WHERE LoanID=?;", (return_date.isoformat(), int(loan_id)))

            # Make book available
            conn.execute("UPDATE Books SET Status='Available' WHERE BookID=?;", (loan["BookID"],))

            # Insert loan history
            conn.execute("""
                INSERT INTO LoanHistory(MemberID, BookID, LoanDate, ReturnDate)
                VALUES(?,?,?,?);
            """, (loan["MemberID"], loan["BookID"], loan["LoanDate"], return_date.isoformat()))

            # Fine if late
            due = date.fromisoformat(loan["DueDate"])
            late_days = max(0, (return_date - due).days)
            fine_amount = round(late_days * FINE_PER_DAY, 2)

            if fine_amount > 0:
                conn.execute("""
                    INSERT INTO Fines(LoanID, FineAmount, FineDate)
                    VALUES(?,?,?)
                    ON CONFLICT(LoanID) DO UPDATE SET FineAmount=excluded.FineAmount, FineDate=excluded.FineDate;
                """, (int(loan_id), fine_amount, return_date.isoformat()))
                st.warning(f"Late {late_days} days. Fine = {fine_amount}")

            conn.commit()
            st.success("Returned ✅")
            refresh()

# ===================== Payments =====================
with tabs[5]:
    st.subheader("Payments")

    st.markdown("## ➕ Add Payment")
    loan_rows = conn.execute("SELECT LoanID FROM Loans ORDER BY LoanID DESC;").fetchall()
    loan_ids = [r["LoanID"] for r in loan_rows]

    if not loan_ids:
        st.info("No loans yet.")
    else:
        loan_id = st.selectbox("LoanID", loan_ids)
        amount = st.number_input("Amount", min_value=0.0, step=1.0, value=0.0)
        method = st.selectbox("PaymentMethod", ["Cash", "Card"])

        if st.button("Add Payment"):
            conn.execute("""
                INSERT INTO Payments(LoanID, PaymentDate, Amount, PaymentMethod)
                VALUES(?,?,?,?);
            """, (int(loan_id), date.today().isoformat(), float(amount), method))
            conn.commit()
            st.success("Payment added ✅")
            refresh()

    st.markdown("## All Payments")
    rows = conn.execute("""
        SELECT p.PaymentID, p.LoanID, p.PaymentDate, p.Amount, p.PaymentMethod
        FROM Payments p
        ORDER BY p.PaymentID DESC;
    """).fetchall()
    st.dataframe(to_df(rows), use_container_width=True)

conn.close()

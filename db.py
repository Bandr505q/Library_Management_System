import sqlite3
from pathlib import Path
from datetime import date

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "library.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def table_exists(conn, name: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?;",
        (name,),
    ).fetchone()
    return row is not None


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Members (
        MemberID INTEGER PRIMARY KEY AUTOINCREMENT,
        Name TEXT NOT NULL,
        Email TEXT UNIQUE,
        Phone TEXT,
        JoinDate TEXT NOT NULL,
        MembershipType TEXT NOT NULL
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Employees (
        EmployeeID INTEGER PRIMARY KEY AUTOINCREMENT,
        Name TEXT NOT NULL,
        Position TEXT NOT NULL,
        Salary REAL NOT NULL,
        HireDate TEXT NOT NULL
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Categories (
        CategoryID INTEGER PRIMARY KEY AUTOINCREMENT,
        CategoryName TEXT NOT NULL UNIQUE
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Books (
        BookID INTEGER PRIMARY KEY AUTOINCREMENT,
        Title TEXT NOT NULL,
        Author TEXT NOT NULL,
        Genre TEXT,
        PublishedYear INTEGER,
        CategoryID INTEGER NOT NULL,
        Status TEXT NOT NULL CHECK (Status IN ('Available','Borrowed')),
        FOREIGN KEY(CategoryID) REFERENCES Categories(CategoryID)
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Loans (
        LoanID INTEGER PRIMARY KEY AUTOINCREMENT,
        MemberID INTEGER NOT NULL,
        BookID INTEGER NOT NULL,
        LoanDate TEXT NOT NULL,
        DueDate TEXT NOT NULL,
        ReturnDate TEXT,
        FOREIGN KEY(MemberID) REFERENCES Members(MemberID),
        FOREIGN KEY(BookID) REFERENCES Books(BookID)
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Payments (
        PaymentID INTEGER PRIMARY KEY AUTOINCREMENT,
        LoanID INTEGER NOT NULL,
        PaymentDate TEXT NOT NULL,
        Amount REAL NOT NULL,
        PaymentMethod TEXT NOT NULL CHECK (PaymentMethod IN ('Cash','Card')),
        FOREIGN KEY(LoanID) REFERENCES Loans(LoanID)
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Fines (
        FineID INTEGER PRIMARY KEY AUTOINCREMENT,
        LoanID INTEGER NOT NULL UNIQUE,
        FineAmount REAL NOT NULL,
        FineDate TEXT NOT NULL,
        FOREIGN KEY(LoanID) REFERENCES Loans(LoanID)
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS LoanHistory (
        HistoryID INTEGER PRIMARY KEY AUTOINCREMENT,
        MemberID INTEGER NOT NULL,
        BookID INTEGER NOT NULL,
        LoanDate TEXT NOT NULL,
        ReturnDate TEXT NOT NULL,
        FOREIGN KEY(MemberID) REFERENCES Members(MemberID),
        FOREIGN KEY(BookID) REFERENCES Books(BookID)
    );
    """)

    conn.commit()
    seed_data(conn)
    conn.close()


def seed_data(conn):
    cur = conn.cursor()
    today = date.today().isoformat()

    cur.execute("SELECT COUNT(*) AS c FROM Categories;")
    if cur.fetchone()["c"] == 0:
        cur.executemany(
            "INSERT INTO Categories(CategoryName) VALUES (?);",
            [("Fiction",), ("Science",), ("History",), ("Technology",)]
        )

    cur.execute("SELECT COUNT(*) AS c FROM Members;")
    if cur.fetchone()["c"] == 0:
        cur.executemany("""
            INSERT INTO Members(Name, Email, Phone, JoinDate, MembershipType)
            VALUES(?,?,?,?,?);
        """, [
            ("Ali Ahmed", "ali@example.com", "0500000001", today, "Normal"),
            ("Sara Khalid", "sara@example.com", "0500000002", today, "Premium"),
            ("Omar Nasser", "omar@example.com", "0500000003", today, "Normal"),
        ])

    cur.execute("SELECT COUNT(*) AS c FROM Employees;")
    if cur.fetchone()["c"] == 0:
        cur.executemany("""
            INSERT INTO Employees(Name, Position, Salary, HireDate)
            VALUES(?,?,?,?);
        """, [
            ("Maha Saleh", "Librarian", 6500, today),
            ("Fahad Saad", "Assistant", 4800, today),
        ])

    cur.execute("SELECT COUNT(*) AS c FROM Books;")
    if cur.fetchone()["c"] == 0:
        cur.executemany("""
            INSERT INTO Books(Title, Author, Genre, PublishedYear, CategoryID, Status)
            VALUES(?,?,?,?,?,?);
        """, [
            ("Clean Code", "Robert C. Martin", "Programming", 2008, 4, "Available"),
            ("A Brief History of Time", "Stephen Hawking", "Science", 1988, 2, "Available"),
            ("Sapiens", "Yuval Noah Harari", "History", 2011, 3, "Available"),
            ("The Great Gatsby", "F. Scott Fitzgerald", "Fiction", 1925, 1, "Available"),
        ])

    cur.execute("SELECT COUNT(*) AS c FROM Loans;")
    if cur.fetchone()["c"] == 0:
        cur.execute("""
            INSERT INTO Loans(MemberID, BookID, LoanDate, DueDate, ReturnDate)
            VALUES(1, 1, ?, ?, NULL);
        """, (today, today))
        cur.execute("UPDATE Books SET Status='Borrowed' WHERE BookID=1;")

    conn.commit()

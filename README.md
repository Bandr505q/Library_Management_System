# 📚 Library Management System (SQLite + Streamlit)

A simple **Library Management System** built using **Python, SQLite, and Streamlit**.

The system allows users to manage books, members, loans, and payments through an interactive web interface.

---

# 🚀 Features

The system provides the following functionalities:

### 1️⃣ View Available Books
Displays all books that are currently available for borrowing.

### 2️⃣ View Loans Details
Shows detailed information about all loans including:
- Member Name
- Book Title
- Loan Date
- Due Date
- Return Date

### 3️⃣ Total Payments
Calculates and displays the total amount of payments made.

### 4️⃣ Manage Members
- Add new members
- Update member information
- Delete members

### 5️⃣ Manage Books
- Add books
- Update book details
- Delete books

### 6️⃣ Borrow and Return Books
- Borrow books for members
- Automatically update book status
- Return books and record history
- Calculate fines for late returns

### 7️⃣ Payments Management
- Add payments for loans
- View all payments
- Calculate total payments

---

# 🗄️ Database Structure

The system uses **SQLite** and includes the following tables:

- Members
- Employees
- Books
- Categories
- Loans
- Payments
- Fines
- LoanHistory

The database is automatically created when the application runs.

---

# 🛠️ Technologies Used

- Python
- SQLite
- Streamlit
- Pandas

---

# ⚙️ Installation

### 1️⃣ Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/library-management-system.git

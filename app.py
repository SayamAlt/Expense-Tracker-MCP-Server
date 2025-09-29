from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os, sqlite3, json, uvicorn

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "expenses.db")

app = FastAPI(title="Expense Tracker API")

def init_db():
    with sqlite3.connect(DB_PATH) as c:
        c.execute(
            """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    amount REAL NOT NULL,
                    category TEXT NOT NULL,
                    subcategory TEXT DEFAULT '',
                    note TEXT DEFAULT ''
                )
            """
        )
        
init_db()

class Expense(BaseModel):
    date: str
    amount: float
    category: str
    subcategory: str | None = ""
    note: str | None = ""
    
@app.post("/expenses")
def add_expense(expense: Expense):
    with sqlite3.connect(DB_PATH) as c:
        cursor = c.execute(
            "INSERT INTO expenses (date, amount, category, subcategory, note) VALUES (?, ?, ?, ?, ?)",
            (expense.date, expense.amount, expense.category, expense.subcategory, expense.note)
        )
        c.commit()
        return {"status": "ok", "id": cursor.lastrowid}
    
@app.get("/expenses")
def list_expenses(start_date: str, end_date: str):
    with sqlite3.connect(DB_PATH) as c:
        cursor = c.execute(
            "SELECT id, date, amount, category, subcategory, note FROM expenses \
            WHERE date BETWEEN ? AND ? ORDER BY id ASC",
            (start_date, end_date)
        )
        cols = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
        return [dict(zip(cols,row)) for row in rows]
    
@app.get("/expenses/summary")
def summarize_expenses(start_date: str, end_date: str):
    with sqlite3.connect(DB_PATH) as c:
        cursor = c.execute(
            "SELECT category, SUM(amount) FROM expenses \
            WHERE date BETWEEN ? AND ? GROUP BY category ORDER BY category ASC",
            (start_date, end_date)
        )
        cols = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
        return [dict(zip(cols,row)) for row in rows]
    
@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):
    with sqlite3.connect(DB_PATH) as c:
        cursor = c.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        c.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Expense not found")
        return {"status": "ok", "deleted": cursor.rowcount}

@app.put("/expenses/{expense_id}")
def update_expense(expense_id: int, expense: Expense):
    with sqlite3.connect(DB_PATH) as c:
        cursor = c.execute(
            "UPDATE expenses SET date = ?, amount = ?, category = ?, subcategory = ?, note = ? WHERE id = ?",
            (expense.date, expense.amount, expense.category, expense.subcategory, expense.note, expense_id)
        )
        c.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Expense not found")
        return {"status": "ok", "updated": cursor.rowcount}
    
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
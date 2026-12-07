from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.routers import auth, categories, expenses


app = FastAPI(title="Expense Tracker API")
app.include_router(auth.router)
app.include_router(categories.router) 
app.include_router(expenses.router)
@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
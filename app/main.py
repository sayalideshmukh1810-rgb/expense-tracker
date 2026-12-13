from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.routers import auth, categories, expenses
from app.routers import analytics, auth, categories, expenses
from app.routers import analytics, auth, budgets, categories, expenses
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import analytics, assistant, auth, budgets, categories, expenses


app = FastAPI(title="Expense Tracker API")


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(categories.router) 
app.include_router(expenses.router)
app.include_router(analytics.router)
app.include_router(budgets.router)
app.include_router(assistant.router)
@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")




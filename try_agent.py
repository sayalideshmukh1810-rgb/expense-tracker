import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.ai.agent import ask

email, question = sys.argv[1], sys.argv[2]
with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == email))
    print(ask(db, user.id, question))
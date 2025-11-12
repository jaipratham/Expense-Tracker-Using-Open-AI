# remove_duplicates.py

from app import create_app, db
from app.models import Expense
from sqlalchemy import func

app = create_app()

with app.app_context():
    duplicates = db.session.query(
        func.min(Expense.id).label("keep_id"),
        Expense.user_id,
        Expense.amount,
        Expense.category,
        Expense.date
    ).group_by(
        Expense.user_id,
        Expense.amount,
        Expense.category,
        Expense.date
    ).subquery()

    deleted = db.session.query(Expense).filter(
        ~Expense.id.in_(
            db.session.query(duplicates.c.keep_id)
        )
    ).delete(synchronize_session=False)

    db.session.commit()
    print(f"{deleted} duplicate expense(s) removed.")

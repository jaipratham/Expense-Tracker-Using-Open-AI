from flask import Blueprint, render_template, request, redirect, url_for,flash,abort
from flask_login import login_required, current_user
from .models import Expense,User
from . import db
from .ocr_extractor import process_bill
from datetime import datetime
from werkzeug.security import generate_password_hash
from functools import wraps

main = Blueprint('main', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)  # Forbidden
        return f(*args, **kwargs)
    return decorated_function

@main.route('/')
@login_required
def home():
    return render_template('home.html')

@main.route('/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    if request.method == 'POST':
        file = request.files.get('bill')
        data = {}
        if file:
            data = process_bill(file)
        amount = request.form.get('amount') or data.get('amount')
        date = request.form.get('date') or data.get('date')
        category = request.form.get('category') or data.get('category')

        if amount and date:
            date_obj=datetime.strptime(date.strip(), '%Y-%m-%d').date()

            existing= Expense.query.filter_by(
                user_id=current_user.id,
                amount=float(amount),
                category=category,
                date=date_obj
            ).first()

            if existing:
                flash("Duplicate expense detected! This expense already exists.", "warning")
                return redirect(url_for('main.add_expense'))
            
            new_expense = Expense(
                amount=float(amount),
                date=datetime.strptime(date, '%Y-%m-%d'),
                category=category,
                user_id=current_user.id
            )
            db.session.add(new_expense)
            db.session.commit()
            flash("Expense added successfully!", "success")
            return redirect(url_for('main.dashboard'))
    return render_template('add_expense.html')

@main.route('/analyze', methods=['GET', 'POST'])
@login_required
def analyze_expenses():
    user_id = current_user.id

    # Get all expenses for this user
    all_expenses = Expense.query.filter_by(user_id=user_id).all()

    # Generate unique years and months from user's expenses
    year_list = sorted({expense.date.year for expense in all_expenses})
    month_list = sorted({expense.date.strftime('%B') for expense in all_expenses},
                        key=lambda m: datetime.strptime(m, '%B').month)

    # Get selected filters from request args
    selected_year = request.args.get('year')
    selected_month = request.args.get('month')

    # Filter expenses based on selected year and month
    filtered_expenses = all_expenses
    if selected_year:
        filtered_expenses = [e for e in filtered_expenses if str(e.date.year) == selected_year]
    if selected_month:
        filtered_expenses = [e for e in filtered_expenses if e.date.strftime('%B') == selected_month]

    # Expense by category
    category_totals = {}
    for expense in filtered_expenses:
        cat = expense.category
        category_totals[cat] = category_totals.get(cat, 0) + expense.amount

    # Monthly expense
    month_totals = {}
    for expense in filtered_expenses:
        m = expense.date.strftime('%B')
        month_totals[m] = month_totals.get(m, 0) + expense.amount

    # Yearly expense
    year_totals = {}
    for expense in filtered_expenses:
        y = expense.date.year
        year_totals[y] = year_totals.get(y, 0) + expense.amount

    return render_template(
        'analyze_expenses.html',
        years=year_list,
        months=month_list,
        selected_year=selected_year,
        selected_month=selected_month,
        filtered_expenses=filtered_expenses,
        expenses=filtered_expenses,  # so that {% if expenses %} works
        category_data=category_totals,
        month_data=month_totals,
        year_data=year_totals
    )



@main.route('/dashboard')
@login_required
def dashboard():
    expenses = Expense.query.filter_by(user_id=current_user.id).order_by(Expense.date.desc()).all()
    return render_template('dashboard.html', expenses=expenses)

@main.route('/admin/dashboard', methods=['GET', 'POST'])
@admin_required
def admin_dashboard():
    if request.method == 'POST':
        # Handle add user form submission
        username = request.form.get('username')
        password = request.form.get('password')
        is_admin = request.form.get('is_admin') == 'on'

        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
        else:
            new_user = User(
                username=username,
                password=generate_password_hash(password, method='pbkdf2:sha256'),
                is_admin=is_admin
            )
            db.session.add(new_user)
            db.session.commit()
            flash('User added successfully!', 'success')
        return redirect(url_for('main.admin_dashboard'))

    users = User.query.all()
    return render_template('admin_dashboard.html', users=users)

@main.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_admin:
        flash("Can't delete admin user.", 'error')
        return redirect(url_for('main.admin_dashboard'))
    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully!', 'success')
    return redirect(url_for('main.admin_dashboard'))


from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

# ✅ Start app context so Flask can track the DB session
with app.app_context():
    admin_username = 'admin'
    new_password = 'admin'

    admin_user = User.query.filter_by(username=admin_username, is_admin=True).first()

    if not admin_user:
        print(f"❌ Admin user '{admin_username}' not found.")
    else:
        admin_user.password = generate_password_hash(new_password)
        db.session.commit()
        print(f"✅ Password reset for admin user '{admin_username}'.")

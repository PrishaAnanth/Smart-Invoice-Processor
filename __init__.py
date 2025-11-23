from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import Config

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()

def create_app():
    # Create Flask app with custom template folder
    app = Flask(__name__, template_folder='templates')

    # ✅ Load app configuration
    app.config.from_object(Config)

    # ✅ Override DB URI (custom PostgreSQL credentials)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:atshu%4010@localhost:5433/invoicedb'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # ✅ Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # ✅ Register main blueprint
    from app.routes import main
    app.register_blueprint(main)

    return app

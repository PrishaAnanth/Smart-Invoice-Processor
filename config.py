# config.py

import os

class Config:
    SECRET_KEY = 'your-secret-key'
    UPLOAD_FOLDER = 'uploads'
    SQLALCHEMY_DATABASE_URI = 'postgresql://postgres:atshu%4010@localhost:5433/invoicedb'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

# This can be outside the class if you need to import it directly
SAP_API_URL = "http://127.0.0.1:5001/api/sap/invoice"


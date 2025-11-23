from app import db  # SQLAlchemy instance
from datetime import datetime
from sqlalchemy.sql import func
class Invoice(db.Model):
    __tablename__ = 'invoice'

    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(100), nullable=False)
    vendor = db.Column(db.String(100), nullable=False)
    date = db.Column(db.String(50))  # You can change to db.Date if parsed before storing
    gst = db.Column(db.String(20))
    total = db.Column(db.String(50))  # Use db.Float if total is stored as float
    sap_doc_number = db.Column(db.String(100))
    file_path = db.Column(db.String(200))

    # ✅ Anomaly detection metadata
    is_anomaly = db.Column(db.Boolean, default=False)
    anomaly_score = db.Column(db.Float, default=0.0)
    anomaly_reason = db.Column(db.String(300), default="No anomalies detected")
    confidence_score = db.Column(db.Float, default=1.0)

    # ✅ This must be a String — NOT Integer
    anomaly = db.Column(db.String(50), default="Not Evaluated")
    created_at = db.Column(db.DateTime, server_default=func.now())

    def __repr__(self):
        return f"<Invoice {self.invoice_no}>"

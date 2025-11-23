import pandas as pd
from sklearn.ensemble import IsolationForest
from datetime import datetime, timedelta
from app.models import Invoice
def to_df(invoices):
    return pd.DataFrame([{
        'total': float(i.total.replace('₹', '').replace(',', '')),
        'gst': float(i.gst.replace('%', '')),
    } for i in invoices])

def detect_anomaly(invoices):
    if len(invoices) < 5:
        return []
    df = to_df(invoices)
    clf = IsolationForest(contamination=0.2)
    preds = clf.fit_predict(df)
    return [inv for inv, p in zip(invoices, preds) if p == -1]

def get_recent_invoices(days=14):
    cutoff = datetime.today().date() - timedelta(days=days)
    recent = Invoice.query.filter(Invoice.date >= cutoff).order_by(Invoice.date.desc()).all()
    return recent
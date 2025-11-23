import csv
import os

import pandas as pd
from sklearn.ensemble import IsolationForest
def save_to_csv(data, sap_doc_number):
    folder = 'extracted_data'
    os.makedirs(folder, exist_ok=True)  # ✅ This creates the folder if it doesn't exist

    path = os.path.join(folder, 'invoice_data.csv')

    file_exists = os.path.isfile(path)
    with open(path, 'a', newline='') as csvfile:
        fieldnames = ['invoice_no', 'vendor', 'gst', 'date', 'total', 'sap_doc_number']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        row = {
            'invoice_no': data.get('invoice_no', ''),
            'vendor': data.get('vendor', ''),
            'gst': data.get('gst', ''),
            'date': data.get('date', ''),
            'total': data.get('total', ''),
            'sap_doc_number': sap_doc_number
        }
        writer.writerow(row)
def run_mvda_analysis(paginated_invoices):
    invoices = paginated_invoices.items
    df = pd.DataFrame([{
        "id": inv.id,
        "invoice_no": inv.invoice_no,
        "vendor": inv.vendor,
        "total": str(inv.total).replace(',', '').strip() if inv.total else 0.0,
        "gst": str(inv.gst).replace(',', '').replace('%', '').strip() if inv.gst else 0.0,
    } for inv in invoices])

    # Convert strings to floats
    df['total'] = pd.to_numeric(df['total'], errors='coerce').fillna(0.0)
    df['gst'] = pd.to_numeric(df['gst'], errors='coerce').fillna(0.0)

    model = IsolationForest(contamination=0.15, random_state=42)
    df['anomaly'] = model.fit_predict(df[['total', 'gst']])
    df['anomaly'] = df['anomaly'].map({1: False, -1: True})

    # Attach anomaly result back to each invoice
    for i, invoice in enumerate(invoices):
        invoice.anomaly_flag = df.iloc[i]['anomaly']

    return paginated_invoices

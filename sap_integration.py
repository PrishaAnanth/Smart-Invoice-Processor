import requests

def send_to_sap(invoice):
    payload = {
        "invoice_no": invoice["invoice_no"],
        "vendor": invoice["vendor"],
        "date": invoice["date"],
        "gst": invoice["gst"],
        "total": invoice["total"]
    }

    url = "http://localhost:5001/api/sap/invoice"  # ✅ Corrected endpoint

    try:
        response = requests.post(url, json=payload, timeout=5)

        if response.status_code == 200:
            return response.json().get("sap_doc_no")  # ✅ Match sap_server response
        else:
            raise Exception(f"SAP Sync Failed: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Error syncing to SAP: {e}")
        raise

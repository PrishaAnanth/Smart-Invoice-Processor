import requests

def post_to_sap_api(invoice_data):
    url = "http://localhost:5001/api/sap/invoice"  # Adjust if needed

    try:
        response = requests.post(url, json=invoice_data)
        response.raise_for_status()
        return response.json().get("sap_document_number")
    except requests.exceptions.RequestException as e:
        print("Error posting to SAP:", e)
        return None

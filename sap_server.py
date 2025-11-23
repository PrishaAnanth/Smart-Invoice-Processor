from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/api/sap/invoice', methods=['POST'])
def receive_invoice():
    data = request.get_json()

    # ✅ Log incoming data to terminal
    print("\n📥 Received invoice data at SAP API:")
    for key, value in data.items():
        print(f"   {key}: {value}")

    # ✅ Simulate SAP document number
    invoice_no = data.get("invoice_no", "UNKNOWN")
    sap_doc_number = "SAP" + str(abs(hash(invoice_no)))[:6]

    print(f"✅ Returning SAP Document Number: {sap_doc_number}\n")

    return jsonify({"sap_doc_no": sap_doc_number}), 200


if __name__ == "__main__":
    print("🚀 SAP Mock Server running at http://127.0.0.1:5001")
    app.run(port=5001)

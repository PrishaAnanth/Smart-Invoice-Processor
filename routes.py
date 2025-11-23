from flask import Blueprint, render_template, request, redirect, url_for, send_file, flash, jsonify
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
import requests
from app.sap_integration import send_to_sap
from app.sap_client import post_to_sap_api
from app.models import Invoice
from app.database import db
from app.ml_utils import detect_anomaly, get_recent_invoices
from app.utils import save_to_csv
from config import SAP_API_URL
from flask import send_from_directory
from dateutil import parser
from app.utils import run_mvda_analysis
from app.anomaly_detector import run_anomaly_and_clustering
from io import BytesIO, StringIO
import pandas as pd

main = Blueprint('main', __name__)
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@main.route('/')
def index():
    return render_template('index.html')


@main.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        file = request.files.get('invoice')
        if file:
            filename = secure_filename(file.filename)

            upload_dir = os.path.join(main.root_path, 'uploads')
            os.makedirs(upload_dir, exist_ok=True)

            filepath = os.path.join(upload_dir, filename)
            file.save(filepath)

            with open('invoice_ground_truth.json') as f:
                ground_truth = json.load(f)

            data = ground_truth.get(filename)
            if not data:
                return f"❌ Ground truth not found for uploaded file: {filename}", 404

            invoice_no = data.get('INVOICE_NO')
            vendor = data.get('VENDOR')
            date = data.get('DATE')
            gst = data.get('GST')
            total = data.get('TOTAL')

            try:
                invoice_date = parser.parse(date).date() if date else None
            except Exception:
                invoice_date = None

            anomaly_results = detect_anomaly([{
                "invoice_no": invoice_no,
                "vendor": vendor,
                "date": date,
                "gst": gst,
                "total": total
            }])
            anomaly_result = anomaly_results[0] if anomaly_results else {}
            is_anomaly = anomaly_result.get('is_anomaly', False)
            anomaly_score = anomaly_result.get('anomaly_score', 0.0)
            anomaly_reason = anomaly_result.get('anomaly_reason', 'No anomalies detected')

            sap_doc_number = post_to_sap_api({
                "invoice_no": invoice_no,
                "vendor": vendor,
                "date": date,
                "gst": gst,
                "total": total
            })

            new_invoice = Invoice(
                invoice_no=invoice_no,
                vendor=vendor,
                date=invoice_date,
                gst=gst,
                total=total,
                sap_doc_number=sap_doc_number,
                file_path=filename,
                is_anomaly=is_anomaly,
                anomaly_score=anomaly_score,
                anomaly_reason=anomaly_reason,
                confidence_score=0.85
            )
            db.session.add(new_invoice)
            db.session.commit()

            print("✅ Saved invoice to DB:", new_invoice.invoice_no)

            save_to_csv({
                'invoice_no': invoice_no,
                'vendor': vendor,
                'date': date,
                'gst': gst,
                'total': total,
                'sap_doc_number': sap_doc_number,
                'confidence_score': 0.85
            }, sap_doc_number)

            return render_template('invoice_details.html', invoice=new_invoice)

    return render_template('upload.html')


@main.route('/invoices')
def invoice_list():
    page = request.args.get('page', 1, type=int)
    paginated_invoices = Invoice.query.order_by(Invoice.date.desc()).paginate(page=page, per_page=10)

    for invoice in paginated_invoices.items:
        if isinstance(invoice.date, str):
            try:
                invoice.date = datetime.strptime(invoice.date, '%Y-%m-%d')
            except ValueError:
                invoice.date = None

    analyzed_invoices = run_mvda_analysis(paginated_invoices)
    return render_template('invoice_list.html', invoices=analyzed_invoices)


@main.route('/view_file/<filename>')
def view_file(filename):
    upload_folder = os.path.join(main.root_path, 'uploads')
    return send_from_directory(upload_folder, filename)


@main.route("/export")
def export_invoices():
    format = request.args.get("format", "csv")

    # Fetch invoices from DB
    invoices = Invoice.query.order_by(Invoice.created_at.desc()).all()

    # Convert to DataFrame
    data = []
    for inv in invoices:
        data.append({
            "Invoice #": inv.invoice_no,
            "Vendor": inv.vendor,
            "Date": inv.date if isinstance(inv.date, str) else inv.date.strftime('%Y-%m-%d') if inv.date else '',

            "Total": inv.total,
            "GST": inv.gst,
            "Status": "Processed" if inv.sap_doc_number else "Pending SAP Sync",
            "Created At": inv.created_at.strftime('%Y-%m-%d %H:%M') if inv.created_at else ''
        })

    df = pd.DataFrame(data)

    if format == 'csv':
        output = BytesIO()
        df.to_csv(output, index=False)
        output.seek(0)
        return send_file(output, mimetype='text/csv', as_attachment=True, download_name='invoices.csv')

    elif format == 'excel':
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Invoices')
        output.seek(0)
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                     as_attachment=True, download_name='invoices.xlsx')


@main.route('/sync_to_sap', methods=['POST'])
def sync_to_sap():
    try:
        data = request.get_json()
        invoice_id = data.get("invoice_id")
        invoice = Invoice.query.get(invoice_id)

        if not invoice:
            return jsonify({"success": False, "message": "Invoice not found"}), 404

        formatted_date = (
            invoice.date if isinstance(invoice.date, str)
            else invoice.date.strftime('%d-%m-%Y') if invoice.date else ''
        )

        sap_doc_number = send_to_sap({
            "invoice_no": invoice.invoice_no,
            "vendor": invoice.vendor,
            "date": formatted_date,
            "gst": invoice.gst,
            "total": invoice.total
        })

        invoice.sap_doc_number = sap_doc_number
        invoice.processing_status = 'Processed'
        db.session.commit()

        return jsonify({
            "success": True,
            "sap_doc_number": sap_doc_number,
            "new_status": "Processed"
        })

    except Exception as e:
        print(f"❌ Error in sync_to_sap route: {e}")
        return jsonify({
            "success": False,
            "message": "Could not connect to SAP integration service."
        }), 500


@main.route('/invoice/<int:invoice_id>')
def invoice_details(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    return render_template('invoice_details.html', invoice=invoice)


@main.route('/recent')
def recent_invoices():
    try:
        recent = get_recent_invoices(days=14)
        return render_template('recent_invoices.html', invoices=recent)
    except Exception as e:
        print(f"❌ Error in /recent route: {e}")
        return "Could not fetch recent invoices", 500


# ✅ Updated Analytics Route
@main.route("/analytics")
def analytics():
    try:
        anomaly_plot_html, cluster_plot_html, anomaly_list = run_anomaly_and_clustering()
        return render_template(
            "analytics.html",
            anomaly_div=anomaly_plot_html,
            cluster_div=cluster_plot_html,
            anomalies=anomaly_list
        )
    except Exception as e:
        print(f"❌ Error in analytics route: {e}")
        return "An error occurred during analytics processing.", 500
@main.route('/delete-invoice/<int:invoice_id>', methods=['POST'])
def delete_invoice(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)

    # Optional: remove the uploaded file
    if invoice.file_path:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], invoice.file_path))
        except Exception as e:
            print(f"⚠️ File deletion error: {e}")

    db.session.delete(invoice)
    db.session.commit()
    flash("Invoice deleted successfully!", "info")
    return redirect(url_for('main.invoice_list'))
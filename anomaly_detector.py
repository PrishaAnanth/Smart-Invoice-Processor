import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.preprocessing import LabelEncoder, StandardScaler
import plotly.express as px
import psycopg2
import warnings

warnings.filterwarnings("ignore")

def run_anomaly_and_clustering():
    df = pd.read_csv("extracted_data/invoice_data.csv")

    # Preprocess
    df["date"] = pd.to_datetime(df["date"], errors='coerce')
    df["timestamp"] = df["date"].astype(np.int64) // 10**9
    df["gst"] = df["gst"].astype(str).str.replace('%', '', regex=False)
    df["gst"] = pd.to_numeric(df["gst"], errors='coerce')
    df["total"] = df["total"].astype(str).str.replace(',', '', regex=False)
    df["total"] = pd.to_numeric(df["total"], errors='coerce')
    le = LabelEncoder()
    df["vendor_encoded"] = le.fit_transform(df["vendor"].astype(str))
    df = df.dropna(subset=["total", "gst", "vendor_encoded", "invoice_no"])

    features = df[["total", "gst", "vendor_encoded"]]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(features)

    # Anomaly detection
    iso = IsolationForest(n_estimators=100, contamination=0.1, random_state=42)
    df["anomaly"] = iso.fit_predict(X_scaled)
    # After assigning df["anomaly"]
    df.to_csv("extracted_data/invoice_data.csv", index=False)  # Already likely in place

    # PCA
    pca = PCA(n_components=2)
    pca_components = pca.fit_transform(X_scaled)
    df["PCA1"] = pca_components[:, 0]
    df["PCA2"] = pca_components[:, 1]

    # Clustering
    kmeans = KMeans(n_clusters=3, random_state=42)
    df["cluster"] = kmeans.fit_predict(X_scaled)

    # ✅ Update anomaly values in PostgreSQL
    try:
        conn = psycopg2.connect(
            dbname="invoicedb",
            user="postgres",
            password="atshu@10",
            host="localhost",
            port="5433"
        )
        cur = conn.cursor()
        for _, row in df.iterrows():
            cur.execute("""
                UPDATE invoice SET anomaly = %s WHERE invoice_no = %s
            """, (int(row["anomaly"]), str(row["invoice_no"])))
        conn.commit()
        cur.close()
        conn.close()
        print("✅ Database updated with anomaly flags.")
    except Exception as e:
        print("❌ Error updating database:", e)

    # Plotly visualizations
    anomaly_fig = px.scatter(
        df, x="PCA1", y="PCA2", color=df["anomaly"].map({1: "Normal", -1: "Anomaly"}),
        title="PCA - Anomaly Detection", color_discrete_map={"Normal": "blue", "Anomaly": "red"}
    )
    cluster_fig = px.scatter(
        df, x="PCA1", y="PCA2", color=df["cluster"].astype(str),
        title="PCA - KMeans Clustering"
    )

    # ✅ Prepare anomalies to display on webpage
    anomalies_detected = df[df["anomaly"] == -1][["invoice_no", "vendor", "total", "gst", "date"]]

    # ✅ Return for rendering in Flask
    return (
        anomaly_fig.to_html(full_html=False),
        cluster_fig.to_html(full_html=False),
        anomalies_detected.to_dict(orient="records")
    )

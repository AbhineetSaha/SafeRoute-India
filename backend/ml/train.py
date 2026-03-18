"""
Training pipeline for the predictive segment-level risk model.

Reads accident data from PostGIS, builds feature vectors per 500m grid cell,
trains a LightGBM regressor on GPU, and saves the model as a pickle file.

Usage:
    python -m ml.train
    # or from backend/:
    python ml/train.py

Requires: lightgbm (GPU build), psycopg2, numpy, scikit-learn
"""
import os
import sys
import math
import numpy as np
from pathlib import Path
from datetime import date

# Ensure backend is on the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ml.features import (
    FEATURE_NAMES,
    GRID_RESOLUTION,
    extract_features_from_cell_data,
    snap_to_grid,
)


def _get_sync_connection():
    """Create a synchronous psycopg2 connection for offline training."""
    import psycopg2
    db_url = os.environ.get(
        "DATABASE_URL",
        "postgresql://saferoute:saferoute@localhost:5432/saferoute",
    )
    # Convert asyncpg URL to psycopg2 format
    db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    return psycopg2.connect(db_url)


def _fetch_grid_data(conn) -> dict:
    """
    Fetch all accident data grouped by 500m grid cells.
    Returns: {(grid_lat, grid_lon): [list of accident dicts]}
    """
    cur = conn.cursor()

    # Fetch accidents with grid cell assignment
    cur.execute("""
        SELECT
            ROUND(latitude / %(res)s) * %(res)s AS grid_lat,
            ROUND(longitude / %(res)s) * %(res)s AS grid_lon,
            severity,
            accident_date,
            cause,
            weather_condition,
            junction_type,
            accident_hour,
            EXTRACT(DOW FROM accident_date)::int AS day_of_week,
            (CURRENT_DATE - accident_date::date) AS days_old
        FROM accidents
        WHERE accident_date >= CURRENT_DATE - INTERVAL '3 years'
    """, {"res": GRID_RESOLUTION})

    cells: dict = {}
    for row in cur.fetchall():
        key = (round(float(row[0]), 4), round(float(row[1]), 4))
        cells.setdefault(key, []).append({
            "severity": row[2],
            "accident_date": row[3],
            "cause": row[4],
            "weather_condition": row[5],
            "junction_type": row[6],
            "accident_hour": row[7],
            "day_of_week": row[8],
            "days_old": int(row[9]) if row[9] is not None else 365,
        })
    cur.close()
    return cells


def _fetch_poi_counts(conn) -> dict:
    """Fetch police station and hospital counts per grid cell."""
    cur = conn.cursor()
    poi_counts: dict = {}

    for poi_type, radius_m, key_name in [
        ("police_station", 1000, "police"),
        ("hospital", 2000, "hospital"),
    ]:
        cur.execute("""
            SELECT
                ROUND(latitude / %(res)s) * %(res)s AS grid_lat,
                ROUND(longitude / %(res)s) * %(res)s AS grid_lon,
                COUNT(*) AS cnt
            FROM safety_pois
            WHERE poi_type = %(poi_type)s
            GROUP BY grid_lat, grid_lon
        """, {"res": GRID_RESOLUTION, "poi_type": poi_type})

        for row in cur.fetchall():
            key = (round(float(row[0]), 4), round(float(row[1]), 4))
            poi_counts.setdefault(key, {"police": 0, "hospital": 0})
            poi_counts[key][key_name] = row[2]

    cur.close()
    return poi_counts


def _fetch_report_counts(conn) -> dict:
    """Fetch community report counts per grid cell."""
    cur = conn.cursor()
    cur.execute("""
        SELECT
            ROUND(latitude / %(res)s) * %(res)s AS grid_lat,
            ROUND(longitude / %(res)s) * %(res)s AS grid_lon,
            COUNT(*) AS cnt,
            COALESCE(SUM(severity), 0) AS sev_sum
        FROM community_reports
        WHERE status != 'dismissed'
          AND expires_at > NOW()
        GROUP BY grid_lat, grid_lon
    """, {"res": GRID_RESOLUTION})

    reports: dict = {}
    for row in cur.fetchall():
        key = (round(float(row[0]), 4), round(float(row[1]), 4))
        reports[key] = {"count": row[2], "severity_sum": row[3]}

    cur.close()
    return reports


def _compute_target(accidents: list) -> float:
    """
    Target variable: weighted severity density for the cell.
    Higher = more dangerous.
    """
    severity_weights = {
        "fatal": 10.0,
        "grievous": 4.0,
        "minor": 1.5,
        "damage_only": 0.5,
    }
    total = 0.0
    for acc in accidents:
        sev = acc.get("severity", "unknown")
        weight = severity_weights.get(sev, 1.0)
        # Recency decay
        days_old = acc.get("days_old", 365)
        recency = math.exp(-days_old / 1095)
        total += weight * recency
    return total


def train():
    print("Connecting to database...")
    conn = _get_sync_connection()

    print("Fetching accident data...")
    cells = _fetch_grid_data(conn)
    print(f"  Found {len(cells)} grid cells with accidents")

    print("Fetching POI data...")
    poi_counts = _fetch_poi_counts(conn)

    print("Fetching community reports...")
    report_counts = _fetch_report_counts(conn)

    conn.close()

    if len(cells) < 10:
        print("ERROR: Not enough data to train. Need at least 10 grid cells.")
        sys.exit(1)

    # Build feature matrix and target vector
    X_list = []
    y_list = []

    for cell_key, accidents in cells.items():
        pois = poi_counts.get(cell_key, {"police": 0, "hospital": 0})
        reps = report_counts.get(cell_key, {"count": 0, "severity_sum": 0})

        # Train with multiple query hours to learn time-dependent patterns
        for query_hour in [None, 8, 14, 20, 1]:
            features = extract_features_from_cell_data(
                accidents=accidents,
                police_count=pois["police"],
                hospital_count=pois["hospital"],
                community_reports=[{"severity": reps["severity_sum"] // max(reps["count"], 1)}]
                if reps["count"] > 0 else [],
                query_hour=query_hour,
            )
            X_list.append(features)
            y_list.append(_compute_target(accidents))

    X = np.array(X_list)
    y = np.array(y_list)
    print(f"  Training set: {X.shape[0]} samples, {X.shape[1]} features")

    # Train-test split
    from sklearn.model_selection import train_test_split

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    print("Training LightGBM model on GPU...")
    import lightgbm as lgb

    # Detect GPU availability and select device
    gpu_available = False
    try:
        # Test if LightGBM GPU build works by creating a small test
        test_model = lgb.LGBMRegressor(device="gpu", n_estimators=1, verbose=-1)
        test_model.fit(X_train[:10], y_train[:10])
        gpu_available = True
        print("  GPU detected — training with GPU acceleration")
    except lgb.basic.LightGBMError:
        print("  GPU not available — falling back to CPU training")

    model = lgb.LGBMRegressor(
        device="gpu" if gpu_available else "cpu",
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_samples=5,
        random_state=42,
        verbose=-1,
        # GPU-specific params (ignored on CPU)
        gpu_use_dp=False,  # single precision is faster
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        callbacks=[lgb.log_evaluation(period=50)],
    )

    # Evaluate
    from sklearn.metrics import root_mean_squared_error, r2_score

    y_pred = model.predict(X_test)
    rmse = root_mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    print(f"  Test RMSE: {rmse:.4f}")
    print(f"  Test R2:   {r2:.4f}")

    # Feature importance
    print("\n  Feature Importance (top 10):")
    importances = sorted(
        zip(FEATURE_NAMES, model.feature_importances_),
        key=lambda x: x[1],
        reverse=True,
    )
    for name, imp in importances[:10]:
        print(f"    {name}: {imp}")

    # Save model as pickle
    import pickle

    model_path = Path(__file__).parent / "models" / "risk_model.pkl"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    with open(model_path, "wb") as f:
        pickle.dump(model, f, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"\nModel saved to {model_path} ({model_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    train()

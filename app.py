import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify, request, render_template, Response

app = Flask(__name__)


# ---------- Database connection ----------
# Connects to the PostGIS database. The password comes from an environment
# variable so it is never written in the code (the repository is public).
def get_connection():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="lilongwe_healthgis",
        user="postgres",
        password=os.environ["DB_PASSWORD"],
    )


# ---------- Route 1: the web page ----------
@app.route("/")
def index():
    return render_template("index.html")


# ---------- Route 2: nearest facilities (nearest-neighbour search) ----------
# <-> is PostGIS's fast nearest-neighbour operator (uses the spatial index).
# ::geography makes ST_Distance return metres instead of degrees.
NEAREST_SQL = """
SELECT
    name,
    type,
    ownership,
    ROUND(ST_Distance(
        geom::geography,
        ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326)::geography
    )::numeric) AS distance_m,
    ST_Y(geom) AS lat,
    ST_X(geom) AS lon
FROM facilities
WHERE district ILIKE 'Lilongwe'
ORDER BY geom <-> ST_SetSRID(ST_MakePoint(%(lon)s, %(lat)s), 4326)
LIMIT %(limit)s;
"""


@app.route("/api/nearest")
def nearest():
    try:
        lat = float(request.args["lat"])
        lon = float(request.args["lon"])
        limit = min(int(request.args.get("limit", 5)), 20)
    except (KeyError, ValueError):
        return jsonify({"error": "Provide numeric lat and lon, e.g. ?lat=-13.98&lon=33.78"}), 400

    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(NEAREST_SQL, {"lat": lat, "lon": lon, "limit": limit})
            rows = cur.fetchall()
    finally:
        conn.close()

    for r in rows:
        r["distance_m"] = float(r["distance_m"])
    return jsonify(rows)


# ---------- Route 3: district boundary ----------
# The district table is stored in a metric projection (EPSG:32736), so it is
# converted to WGS84 (EPSG:4326) for the web map, then simplified.
BOUNDARY_SQL = """
SELECT ST_AsGeoJSON(
    ST_SimplifyPreserveTopology(
        ST_Transform(ST_Union(geom), 4326),
        0.0005
    )
)
FROM districts
WHERE district ILIKE 'Lilongwe';
"""


@app.route("/api/boundary")
def boundary():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(BOUNDARY_SQL)
            geojson = cur.fetchone()[0]
    finally:
        conn.close()
    return Response(geojson, mimetype="application/json")


# ---------- Route 4: underserved areas (buffer and overlay analysis) ----------
# 1. Convert district and facilities to a metric projection so distances are in metres.
# 2. Buffer every facility by the chosen distance and merge the circles (ST_Union).
# 3. Subtract the covered area from the district (ST_Difference) = underserved areas.
# 4. Return the shape and the percentage of the district it covers.
GAPS_SQL = """
WITH d AS (
    SELECT ST_Union(ST_Transform(geom, 32736)) AS g
    FROM districts
    WHERE district ILIKE 'Lilongwe'
),
covered AS (
    SELECT ST_Union(ST_Buffer(ST_Transform(geom, 32736), %(metres)s)) AS g
    FROM facilities
),
gap AS (
    SELECT ST_Difference(d.g, covered.g) AS g, d.g AS district_g
    FROM d, covered
)
SELECT
    ST_AsGeoJSON(ST_Transform(ST_SimplifyPreserveTopology(g, 50), 4326)),
    ROUND((100 * ST_Area(g) / ST_Area(district_g))::numeric, 1)
FROM gap;
"""


@app.route("/api/gaps")
def gaps():
    try:
        km = float(request.args.get("km", 5))
    except ValueError:
        return jsonify({"error": "km must be a number"}), 400
    km = max(0.5, min(km, 20))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(GAPS_SQL, {"metres": km * 1000})
            geojson, pct = cur.fetchone()
    finally:
        conn.close()

    return Response(
        json.dumps({"km": km, "gap_percent": float(pct), "gap": json.loads(geojson)}),
        mimetype="application/json",
    )


if __name__ == "__main__":
    app.run(debug=True)
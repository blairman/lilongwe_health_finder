# Lilongwe Health Facility Finder

A database-driven web application that helps people find the nearest health
facilities in Lilongwe district and shows which areas are underserved.

## The spatial problem
1. Where is the nearest health facility to any point in Lilongwe district?
2. Which parts of the district are more than 2, 5 or 10 km from any facility?

## Spatial analysis methods
| Method | Used for | PostGIS functions |
|---|---|---|
| Nearest-neighbour search | The 5 closest facilities to a clicked point, with distance in metres | `ST_Distance`, `<->` (KNN), `::geography` |
| Buffer and overlay analysis | Underserved areas and the percentage of the district they cover | `ST_Buffer`, `ST_Union`, `ST_Difference`, `ST_Area` |
| Boundary clipping and reprojection | Limiting results to Lilongwe district | `ST_Transform`, `ST_Union`, attribute filtering |

## Features
- Click the map, or use "Use my location", to find the 5 nearest facilities
- Popup showing the place name of the selected point
- "Show underserved areas" layer at 2, 5 or 10 km, with the percentage uncovered


## Technology
- PostgreSQL + PostGIS (database and spatial analysis)
- Python Flask (backend API)
- Leaflet + OpenStreetMap (web map)

## Data sources
- Malawi Health Facility Registry (Health Cluster, via HDX)
- Malawi administrative boundaries (HDX)
- Place names: OpenStreetMap contributors

## How to run
1. Install PostgreSQL with PostGIS and Python 3.
2. Create the database and load the data:
3. Install the Python packages:
   pip install -r requirements.txt
4. Set the database password and start the app (Windows):
   set DB_PASSWORD=your_postgres_password
   python app.py
 
5. Open http://127.0.0.1:5000 in your browser (internet is needed for the map tiles).

## Limitations
- Distances are straight-line, not travel distance along roads
- Coverage uses all facilities in the registry regardless of capacity or services
- Place names depend on what is mapped in OpenStreetMap


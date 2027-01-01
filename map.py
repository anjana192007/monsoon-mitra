"""Monsoon Mitra: turn saved reports into map.html."""
import html
import json
import sqlite3
import time
import urllib.parse
import urllib.request

COLORS = {"High": "red", "Medium": "orange", "Low": "green"}


def find_place(location):
    """Look up the location, then just its last part (usually the village)."""
    for place in (location, location.split(",")[-1]):
        query = urllib.parse.urlencode(
            {"q": place.strip() + ", Kerala, India", "format": "json", "limit": 1})
        request = urllib.request.Request(
            "https://nominatim.openstreetmap.org/search?" + query,
            headers={"User-Agent": "MonsoonMitra-student-prototype"})
        with urllib.request.urlopen(request, timeout=20) as response:
            results = json.load(response)
        time.sleep(1)  # the free service allows about one request a second
        if results:
            return float(results[0]["lat"]), float(results[0]["lon"])
    return None


pins = []
db = sqlite3.connect("reports.db")
for number, kind, location, description, urgency in db.execute(
        "SELECT id, type, location, description, urgency FROM reports"):
    point = find_place(location)
    if point is None:
        print("Could not find a place for report", number, location)
        continue
    parts = [f"#{number} {kind} ({urgency})", location, description, "Approximate location"]
    pins.append([point[0], point[1], COLORS.get(urgency, "blue"),
                 "<br>".join(html.escape(p) for p in parts)])

page = """<!DOCTYPE html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Monsoon Mitra reports</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>html,body,#map{height:100%;margin:0}</style>
<div id="map"></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script>
var map = L.map('map').setView([9.4, 76.55], 11);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
  {attribution: '&copy; OpenStreetMap contributors'}).addTo(map);
PINS.forEach(function (p) {
  L.circleMarker([p[0], p[1]], {radius: 10, color: p[2], fillOpacity: 0.7})
    .addTo(map).bindPopup(p[3]);
});
</script>
"""
with open("map.html", "w", encoding="utf-8") as file:
    file.write(page.replace("PINS", json.dumps(pins).replace("<", "\\u003c")))
print("map.html created with", len(pins), "pin(s)")

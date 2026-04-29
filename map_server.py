import logging
import os

from dotenv import load_dotenv
from flask import Flask, render_template, session, request
import folium
import requests
from functools import lru_cache

import data_collection
from data_collection import ScraperError

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-fallback-key')


COUNTRY_NAME_MAP = {
    "United States": "United States of America",
    "Türkiye": "Turkey",
    "Czech Republic": "Czechia",
    "Bosnia-Herzegovina": "Bosnia and Herz.",
    "DR Congo": "Dem. Rep. Congo",
    "Dominican Republic": "Dominican Rep.",
    "Ivory Coast": "Côte d'Ivoire",
    "Trinidad/Tobago": "Trinidad and Tobago",
}

GEOJSON_URL = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson'


@lru_cache(maxsize=1)
def get_geojson_data():
    try:
        response = requests.get(GEOJSON_URL)
        return response.json()
    except Exception as e:
        logger.error("Error fetching GeoJSON: %s", e)
        return None

def get_all_countries():
    geojson_data = get_geojson_data()
    if not geojson_data:
        return set()
    countries = set()
    for feature in geojson_data.get('features', []):
        props = feature.get('properties', {})
        name = props.get('NAME') or props.get('NAME_EN') or props.get('admin') or props.get('name') or ''
        if name:
            countries.add(name)
    return countries

def create_folium_map(country_list):
    """Create an interactive Folium map with highlighted countries."""
    mapped_set = {COUNTRY_NAME_MAP.get(c, c) for c in country_list}

    geojson_data = get_geojson_data()
    if not geojson_data:
        return None

    m = folium.Map(
        location=[20, 0],
        zoom_start=2,
        min_zoom=2,
        max_bounds=True,
        tiles='cartodbdark_matter'
    )

    def style_function(feature):
        props = feature.get('properties', {})
        name = props.get('NAME') or props.get('NAME_EN') or props.get('admin') or props.get('name') or ''
        if name in mapped_set:
            return {
                'fillColor': '#7fa650',
                'color': '#ffffff',
                'weight': 0.5,
                'fillOpacity': 0.8,
            }
        return {
            'fillColor': '#2b2b2b',
            'color': '#1e1e1e',
            'weight': 0.5,
            'fillOpacity': 0.5,
        }

    def highlight_function(feature):
        return {
            'weight': 2,
            'color': '#ffffff',
            'fillOpacity': 1.0,
        }

    folium.GeoJson(
        geojson_data,
        style_function=style_function,
        highlight_function=highlight_function,
        tooltip=folium.GeoJsonTooltip(fields=['NAME'], aliases=['Country:']),
    ).add_to(m)

    return m.get_root().render()


@app.route('/map')
def serve_map():
    """Serve the interactive Folium map as HTML."""
    username = request.args.get('user', '')
    if username:
        try:
            country_list = data_collection.countries_list(username)
        except ScraperError:
            country_list = []
    else:
        country_list = session.get('countries_list', [])

    html = create_folium_map(country_list)
    if html:
        return html
    return "Error generating map", 500


@app.route('/')
def index():
    """Serve the HTML page."""
    username = request.args.get('user', '')

    if not username:
        return render_template('home.html')

    try:
        countries_to_highlight = data_collection.countries_list(username)
    except ScraperError as e:
        return render_template('error.html', username=username, error_message=str(e))

    session['countries_list'] = countries_to_highlight
    
    # Calculate missing countries
    mapped_set = {COUNTRY_NAME_MAP.get(c, c) for c in countries_to_highlight}
    all_countries = get_all_countries()
    missing_countries = sorted(list(all_countries - mapped_set))

    return render_template('passport.html', countries=countries_to_highlight, missing_countries=missing_countries, username=username)


if __name__ == '__main__':
    logger.info("Starting Flask server...")
    logger.info("Main page: http://localhost:5000/")
    app.run()

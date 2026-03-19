from flask import Flask, render_template_string, session, request
import folium
import requests
import data_collection
import my_secrets

app = Flask(__name__)
app.secret_key = my_secrets.secrets['flask_secret_key']

home_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chess Passport</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }
        .container {
            background: white;
            padding: 40px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            text-align: center;
        }
        h1 { color: #333; margin-bottom: 10px; }
        p { color: #666; margin-bottom: 30px; }
        input[type="text"] {
            padding: 12px 16px;
            border: 2px solid #ddd;
            border-radius: 5px;
            font-size: 16px;
            width: 250px;
        }
        button {
            padding: 12px 24px;
            background-color: #007bff;
            color: white;
            border: none;
            border-radius: 5px;
            font-size: 16px;
            cursor: pointer;
        }
        button:hover { background-color: #0056b3; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Chess Passport</h1>
        <p>Enter a Chess.com username to see their passport map</p>
        <form action="/" method="get">
            <input type="text" name="user" placeholder="Chess.com username" required>
            <button type="submit">Search</button>
        </form>
    </div>
</body>
</html>
"""

html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chess Passport - {{ username }}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 30px;
        }
        .map-container {
            text-align: center;
            margin: 20px 0;
        }
        .map-container iframe {
            width: 100%;
            height: 600px;
            border: 2px solid #ddd;
            border-radius: 5px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
        }
        .refresh-btn {
            display: inline-block;
            margin-top: 20px;
            padding: 10px 20px;
            background-color: #007bff;
            color: white;
            text-decoration: none;
            border-radius: 5px;
            transition: background-color 0.3s;
        }
        .refresh-btn:hover {
            background-color: #0056b3;
        }
        .info {
            margin-top: 20px;
            padding: 15px;
            background-color: #f8f9fa;
            border-left: 4px solid #007bff;
            border-radius: 4px;
        }
        .countries-list {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
        }
        .country-tag {
            background-color: #88E788;
            color: white;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 14px;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Chess Passport - {{ username }}</h1>

        <div style="text-align: center; margin-bottom: 20px;">
            <form action="/" method="get" style="display: inline;">
                <input type="text" name="user" placeholder="Chess.com username" value="{{ username }}" style="padding: 8px 12px; border: 1px solid #ddd; border-radius: 5px; font-size: 14px;">
                <button type="submit" class="refresh-btn" style="margin-top: 0;">Search</button>
            </form>
        </div>

        <div class="map-container">
            <iframe src="/map?user={{ username }}" frameborder="0"></iframe>
        </div>

        <div class="info">
            <h3>Featured Countries ({{ countries|length }} total):</h3>
            <p>This map highlights:</p>
            <div class="countries-list">
                {% for country in countries %}
                    <span class="country-tag">{{ country }}</span>
                {% endfor %}
            </div>
            <p style="margin-top: 15px;">The highlighted countries appear in <span style="color: #88E788; font-weight: bold;">green</span>, while other countries are shown in light gray.</p>
        </div>
    </div>
</body>
</html>
"""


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


def create_folium_map(country_list):
    """Create an interactive Folium map with highlighted countries."""
    mapped_set = {COUNTRY_NAME_MAP.get(c, c) for c in country_list}

    try:
        response = requests.get(GEOJSON_URL)
        geojson_data = response.json()
    except Exception as e:
        print(f"Error fetching GeoJSON: {e}")
        return None

    m = folium.Map(location=[20, 0], zoom_start=2, tiles='cartodbpositron')

    def style_function(feature):
        props = feature.get('properties', {})
        name = props.get('NAME') or props.get('NAME_EN') or props.get('admin') or props.get('name') or ''
        if name in mapped_set:
            return {
                'fillColor': '#88E788',
                'color': 'black',
                'weight': 0.8,
                'fillOpacity': 0.7,
            }
        return {
            'fillColor': '#d3d3d3',
            'color': 'black',
            'weight': 0.5,
            'fillOpacity': 0.4,
        }

    def highlight_function(feature):
        return {
            'weight': 2,
            'fillOpacity': 0.85,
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
        country_list = data_collection.countries_list(username)
    else:
        country_list = session.get('countries_list', [])

    html = create_folium_map(country_list)
    if html:
        return html
    return "Error generating map", 500


@app.route('/')
def index():
    """Serve the HTML page"""
    username = request.args.get('user', '')

    if not username:
        return render_template_string(home_template)

    countries_to_highlight = data_collection.countries_list(username)
    session['countries_list'] = countries_to_highlight
    return render_template_string(html_template, countries=countries_to_highlight, username=username)


if __name__ == '__main__':
    print("Starting Flask server...")
    print("Main page: http://localhost:5000/")

    app.run(debug=True, host='0.0.0.0', port=5000)

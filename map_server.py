from flask import Flask, send_file, render_template_string, session, request, redirect
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib
import io
import requests
import time
import data_collection
import my_secrets

# Use non-interactive backend for server environments
matplotlib.use('Agg')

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
    <title>Highlighted Countries Map</title>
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
        .map-image {
            max-width: 100%;
            height: auto;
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
            <img src="/map.png?t={{ cache_bust }}" alt="World Map with Highlighted Countries" class="map-image">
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

def create_static_map(country_list, width=15, height=10, dpi=150):
    """Create a static map image with highlighted countries"""
    
    # Download world GeoJSON data
    world_geojson_url = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson'
    
    try:
        response = requests.get(world_geojson_url)
        geojson_data = response.json()
        
        # Convert to GeoDataFrame
        world = gpd.GeoDataFrame.from_features(geojson_data['features'])
        
        # Get country names (handle different property names)
        world['country_name'] = world.apply(lambda row: 
            row.get('NAME') or 
            row.get('NAME_EN') or 
            row.get('admin') or 
            row.get('name') or 
            "Unknown", axis=1)
        
        # Translate Chess.com names to GeoJSON names
        mapped_list = [COUNTRY_NAME_MAP.get(c, c) for c in country_list]

        # Create highlighting column
        world['highlighted'] = world['country_name'].isin(mapped_list)
        
        # Create the plot
        fig, ax = plt.subplots(1, 1, figsize=(width, height), dpi=dpi)
        
        # Plot all countries in light gray first
        world.plot(ax=ax, color='#d3d3d3', edgecolor='black', linewidth=0.5, alpha=0.6)
        
        # Plot highlighted countries in red
        highlighted_countries = world[world['highlighted']]
        if not highlighted_countries.empty:
            highlighted_countries.plot(ax=ax, color='#88E788', edgecolor='black', linewidth=0.8)
        
        # Customize the map
        #ax.set_title('Highlighted Countries Map', fontsize=20, fontweight='bold', pad=20)
        ax.axis('off')  # Remove axes
        
        # Set world bounds to prevent excessive white space
        ax.set_xlim(-180, 180)
        ax.set_ylim(-90, 90)
        
        # Remove margins
        plt.tight_layout(pad=0.1)
        
        # Save to BytesIO object
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight', 
                   facecolor='white', edgecolor='none', dpi=dpi)
        img_buffer.seek(0)
        plt.close(fig)  # Free memory
        
        return img_buffer
        
    except Exception as e:
        print(f"Error creating map: {e}")
        return None

@app.route('/map.png')
def serve_map():
    """Serve the map image"""
    countries_to_highlight = session.get('countries_list', [])
    img_buffer = create_static_map(countries_to_highlight)

    if img_buffer:
        return send_file(img_buffer, mimetype='image/png', as_attachment=False)
    else:
        return "Error generating map", 500

@app.route('/')
def index():
    """Serve the HTML page"""
    username = request.args.get('user', '')

    if not username:
        return render_template_string(home_template)

    countries_to_highlight = data_collection.countries_list(username)
    session['countries_list'] = countries_to_highlight
    return render_template_string(html_template, countries=countries_to_highlight, username=username, cache_bust=int(time.time()))

if __name__ == '__main__':
    print("🚀 Starting Flask server...")
    print("📍 Main page: http://localhost:5000/")
    print("🖼️ Direct image: http://localhost:5000/map.png")
    
    app.run(debug=True, host='0.0.0.0', port=5000)

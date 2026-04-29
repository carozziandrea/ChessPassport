# ChessPassport

ChessPassport is a simple web application that allows you to visualize the "Passport" awards of any Chess.com user on an interactive world map.

## Features

- **Interactive Map**: Displays a world map using Folium, highlighting the countries from which you've collected a passport award on Chess.com.
- **Dynamic Scraping**: Uses Playwright to dynamically fetch your latest awards directly from your Chess.com profile.
- **Easy to Use**: Just enter a Chess.com username and let the app do the rest!

## Technology Stack

- **Backend**: Python, Flask
- **Frontend**: HTML, CSS, Folium (Leaflet.js)
- **Data Collection**: BeautifulSoup4, Playwright
- **Dependency Management**: uv

## Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/ChessPassport.git
   cd ChessPassport/chesspassport
   ```

2. **Set up the environment with uv**:
   This project uses [uv](https://github.com/astral-sh/uv) for fast dependency management.
   ```bash
   uv sync
   ```

3. **Install Browser Binaries**:
   Playwright requires a browser to scrape dynamically. Install it with:
   ```bash
   uv run playwright install chromium
   ```

4. **Environment Variables**:
   Create a `.env` file in the `chesspassport` directory:
   ```env
   FLASK_SECRET_KEY=your_super_secret_key_here
   ```

## How to Run

Start the Flask server:
```bash
uv run python map_server.py
```

Open your browser and navigate to:
```
http://localhost:5000/
```

Enter a valid Chess.com username (e.g., `Hikaru`, `MagnusCarlsen`) and explore their passports!

## Screenshots

![Screenshot 1](static/screen1.png)

![Screenshot 2](static/screen2.png)

## Contributing
Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com/yourusername/ChessPassport/issues).

from fastapi import FastAPI
from typing import Optional
import requests

app = FastAPI(title="XRMG Engine 10.0 API")

# ===============================================================
# USER SETTINGS (personalized)
# ===============================================================

TICKET_MIN = 150
TICKET_MAX = 250
TICKET_MED_BIG = 180
TICKET_MED_SMALL = 150
CONVERSION_RATE = 0.20  # 20%

# ===============================================================
# PRIMARY CITIES
# ===============================================================

primary = [
    {"city": "Kansas City MO", "hours": 3.5, "population": 508000, "income": 64000, "lgbt": 0.70, "hotel": 0.92},
    {"city": "Bentonville AR", "hours": 2.1, "population": 57000, "income": 89000, "lgbt": 0.63, "hotel": 0.85},
    {"city": "Rogers AR", "hours": 2.0, "population": 72000, "income": 74000, "lgbt": 0.58, "hotel": 0.77},
    {"city": "Fayetteville AR", "hours": 1.9, "population": 95000, "income": 68000, "lgbt": 0.65, "hotel": 0.72},
    {"city": "Oklahoma City OK", "hours": 1.7, "population": 700000, "income": 61000, "lgbt": 0.52, "hotel": 0.65},
    {"city": "Wichita KS", "hours": 2.4, "population": 395000, "income": 54000, "lgbt": 0.49, "hotel": 0.55},
    {"city": "Springfield MO", "hours": 2.1, "population": 170000, "income": 52000, "lgbt": 0.50, "hotel": 0.53},
]

# ===============================================================
# WEATHER (Fayetteville proxy)
# ===============================================================

def get_weather_score():
    lat, lon = 36.0822, -94.1719
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m,precipitation_probability&timezone=America%2FChicago"
    try:
        data = requests.get(url).json()
        temp = data["hourly"]["temperature_2m"][0]
        rain = data["hourly"]["precipitation_probability"][0]
        cold_factor = max(0, 10 - temp) / 10
        rain_factor = rain / 100
        return cold_factor * 0.7 + rain_factor * 0.3
    except:
        return 0.5  # fallback

# ===============================================================
# SCORING AND REVENUE
# ===============================================================

def city_score(pop, inc, lgbt, hotel, hours, weather_score):
    return (
        (pop / 508000) * 0.25 +
        (inc / 89000) * 0.20 +
        lgbt * 0.25 +
        hotel * 0.20 +
        (1 - hours/4) * 0.05 +
        weather_score * 0.05
    )

def expected_revenue(score, ticket):
    demand = score * 1.3
    calls = demand * 10
    conversions = calls * CONVERSION_RATE
    return conversions * ticket

def nights(score, pop, hotel, hours, weather):
    base = score + (hotel * 0.7) + (weather * 0.4)
    if hours > 2.5:
        base += 0.2
    if pop < 200000:
        base -= 0.2
    if base >= 1.8:
        return 3
    if base >= 1.2:
        return 2
    return 1

# ===============================================================
# MAIN ROUTE ENDPOINT
# ===============================================================

@app.get("/route")
def get_route(
    leg1: Optional[str] = None,
    leg2: Optional[str] = None,
    leg3: Optional[str] = None
):
    weather = get_weather_score()

    # Build primary city table
    results = []
    for c in primary:
        score = city_score(c["population"], c["income"], c["lgbt"], c["hotel"], c["hours"], weather)
        revenue = expected_revenue(score, TICKET_MED_BIG)
        nights_stay = nights(score, c["population"], c["hotel"], c["hours"], weather)

        results.append({
            "city": c["city"],
            "score": score,
            "revenue": revenue,
            "nights": nights_stay
        })

    # Sort by score
    results = sorted(results, key=lambda x: x["score"], reverse=True)

    # LEG 1 OPTIONS
    leg1_options = results[:3]

    # If user hasn't selected LEG 1 yet → return only LEG 1
    if not leg1:
        return {
            "LEG1_options": leg1_options,
            "message": "Escolha leg1 usando /route?leg1=NomeDaCidade"
        }

    # LEG 2 OPTIONS
    leg2_pool = [r for r in results if r["city"] != leg1][:3]

    if not leg2:
        return {
            "LEG1_selected": leg1,
            "LEG2_options": leg2_pool,
            "message": "Escolha leg2 usando /route?leg1=...&leg2=NomeDaCidade"
        }

    # LEG 3 OPTIONS
    leg3_pool = [r for r in results if r["city"] not in [leg1, leg2]][:3]

    if not leg3:
        return {
            "LEG1_selected": leg1,
            "LEG2_selected": leg2,
            "LEG3_options": leg3_pool,
            "message": "Escolha leg3 usando /route?leg1=...&leg2=...&leg3=NomeDaCidade"
        }

    # FINAL
    return {
        "FINAL_ROUTE": {
            "LEG1": leg1,
            "LEG2": leg2,
            "LEG3": leg3
        },
        "message": "Rota final calculada."
    }

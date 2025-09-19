# positioning.py
import requests

def get_location_from_ip(ip: str):
    try:
        response = requests.get(f"https://ipinfo.io/{ip}/json")
        data = response.json()
        lat, lng = map(float, data["loc"].split(","))
        return lat, lng
    except Exception:
        # default fallback
        return 59.8586, 17.6389  # Uppsala

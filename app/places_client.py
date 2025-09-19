import os
import requests
from typing import List

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    # When testing without a key, allow mocked mode
    GOOGLE_API_KEY = None

def google_places_nearby(lat: float, lng: float, radius_m: int = 3000) -> List[dict]:
    """Calls Google Places. If GOOGLE_API_KEY is not set, raises an exception so tests can use mocks.
    Uses the v1 searchNearby POST endpoint when key is present; otherwise caller should mock.
    """
    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY not set — use mocks in tests or set the env var")

    # Fixed: Removed extra quote and added proper headers
    url = "https://places.googleapis.com/v1/places:searchNearby"
    
    # Fixed: Added proper headers for v1 API
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_API_KEY,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.rating,places.priceLevel,places.types,places.id"
    }
    
    # Fixed: Updated body format for v1 API
    body = {
        "includedTypes": ["restaurant"],
        "maxResultCount": 20,
        "locationRestriction": {
            "circle": {
                "center": {
                    "latitude": lat,
                    "longitude": lng
                },
                "radius": float(radius_m)
            }
        }
    }
    
    # Fixed: Added headers to the request
    resp = requests.post(url, json=body, headers=headers, timeout=10.0)
    resp.raise_for_status()
    data = resp.json()
    
    # Fixed: v1 API returns 'places' not 'results' or 'candidates'
    if "places" in data:
        # Convert v1 format to legacy format for compatibility
        converted_places = []
        for place in data["places"]:
            converted_place = {
                "name": place.get("displayName", {}).get("text", ""),
                "formatted_address": place.get("formattedAddress", ""),
                "geometry": {
                    "location": {
                        "lat": place.get("location", {}).get("latitude", 0),
                        "lng": place.get("location", {}).get("longitude", 0)
                    }
                },
                "rating": place.get("rating", 0),
                "price_level": place.get("priceLevel", None),
                "types": place.get("types", []),
                "place_id": place.get("id", "")
            }
            converted_places.append(converted_place)
        return converted_places
    
    # Fallback for other response formats
    if "results" in data:
        return data["results"]
    if "candidates" in data:
        return data["candidates"]
    
    return []

# Test function to verify the API works
def test_google_places():
    """Test function to verify Google Places API is working"""
    if not GOOGLE_API_KEY:
        print("❌ GOOGLE_API_KEY not set")
        return False
    
    try:
        # Test with NYC coordinates
        places = google_places_nearby(40.7128, -74.0060, 1000)
        print(f"✅ Found {len(places)} restaurants")
        
        if places:
            print(f"First restaurant: {places[0].get('name', 'Unknown')}")
            print(f"Address: {places[0].get('formatted_address', 'Unknown')}")
            print(f"Rating: {places[0].get('rating', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing Google Places API: {e}")
        return False

if __name__ == "__main__":
    test_google_places()
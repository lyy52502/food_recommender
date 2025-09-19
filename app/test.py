import requests
import os

# Test your Google API key
GOOGLE_API_KEY = "AIzaSyChNvvySlP6awZ_SpeeAdr_RueHZzdwV6I"  # Your key

def test_places_api():
    """Test the Google Places API with a simple nearby search"""
    
    # Try the new Places API v1 (what your code uses)
    print("Testing Places API v1 (New)...")
    url = f"https://places.googleapis.com/v1/places:searchNearby"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_API_KEY,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress"
    }
    
    body = {
        "includedTypes": ["restaurant"],
        "maxResultCount": 5,
        "locationRestriction": {
            "circle": {
                "center": {
                    "latitude": 40.7128,
                    "longitude": -74.0060
                },
                "radius": 1000.0
            }
        }
    }
    
    response = requests.post(url, json=body, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code != 200:
        print("\nTrying legacy Places API...")
        # Fallback to legacy API
        test_legacy_places_api()

def test_legacy_places_api():
    """Test the legacy Google Places API"""
    url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    
    params = {
        "location": "40.7128,-74.0060",  # NYC
        "radius": 1000,
        "type": "restaurant",
        "key": GOOGLE_API_KEY
    }
    
    response = requests.get(url, params=params)
    print(f"Legacy API Status Code: {response.status_code}")
    print(f"Legacy API Response: {response.text[:500]}...")  # First 500 chars

if __name__ == "__main__":
    test_places_api()
import os
import math
import traceback
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import requests
from openai import OpenAI
from positioning import get_location_from_ip
from typing import Optional, Dict
# Load environment variables from .env file
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

# --- Config ---
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

print(f"🔑 GOOGLE_API_KEY: {'✅ Set' if GOOGLE_API_KEY else '❌ Missing'}")
print(f"🔑 OPENAI_API_KEY: {'✅ Set' if OPENAI_API_KEY else '❌ Missing'}")

if not GOOGLE_API_KEY or not OPENAI_API_KEY:
    print("⚠️  Warning: Missing API keys - some features will fail")

OPENAI_CLIENT = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

app = FastAPI(title="Food Recommender")

# --- Pydantic models ---


class Weights(BaseModel):
    distance: float
    rating: float
    taste: float
    price: float
    diet: float

class RecommendRequest(BaseModel):
    lat: Optional[float] = None   # Optional for automatic positioning
    lng: Optional[float] = None
    radius_m: int
    taste: str
    diet: str
    weights: Weights

class Prefs(BaseModel):
    lat: Optional[float] = None
    lng: Optional[float] = None
    radius_m: int = 3000
    taste: str = ""
    diet: str = ""
    weights: Weights

PRICE_MAP = {
    "PRICE_LEVEL_FREE": 0,
    "PRICE_LEVEL_INEXPENSIVE": 1,
    "PRICE_LEVEL_MODERATE": 2,
    "PRICE_LEVEL_EXPENSIVE": 3,
    "PRICE_LEVEL_VERY_EXPENSIVE": 4
}


def safe_price_level(place):
    pl = place.get("price_level")
    if pl is None:
        return None
    if isinstance(pl, int) or isinstance(pl, float):
        return pl
    return PRICE_MAP.get(str(pl), None)

# --- Helper Functions ---
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1 = math.radians(lat1); phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1); dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def normalize_distance_km(d_km):
    return 1.0 / (1.0 + d_km)

def normalize_rating(rating):
    return (rating or 0.0) / 5.0

def normalize_price(price_level):
    if not price_level:
        return 0.5
    return 1.0 / (price_level + 1.0)

def taste_score(user_taste, place):
    name = str(place.get("name", "")).lower()  # Convert to string
    types_list = place.get("types", [])
    types = ",".join([str(t).lower() for t in types_list])
    if not user_taste:
        return 0.5
    t = user_taste.lower()
    if t in name or t in types:
        return 1.0
    return 0.5

def diet_score(user_diet, place):
    if not user_diet:
        return 0.5
    types_list = place.get("types", [])
    types = ",".join([str(t).lower() for t in types_list])
    if str(user_diet).lower() in types:
        return 1.0
    return 0.0


def score_place(place, prefs: Prefs):
    try:
        print(f"DEBUG: Starting to score {place.get('name')}")
        print(f"  Geometry: {place.get('geometry', {})}")
        print(f"  Location: {place['geometry']['location']}")
        print(f"  Lat type: {type(place['geometry']['location']['lat'])}, value: {place['geometry']['location']['lat']}")
        print(f"  Lng type: {type(place['geometry']['location']['lng'])}, value: {place['geometry']['location']['lng']}")
        
        lat = float(place["geometry"]["location"]["lat"])
        lng = float(place["geometry"]["location"]["lng"])
        print(f"  Converted lat: {lat}, lng: {lng}")
        
        d_km = haversine_km(prefs.lat, prefs.lng, lat, lng)
        print(f"  Distance: {d_km}")
        
  
        
    except Exception as e:
        print(f"❌ Error scoring place {place.get('name', 'Unknown')}: {e}")
        print(f"  Full error details: {type(e).__name__}: {str(e)}")
        return None

def score_place(place, prefs: Prefs):
    try:
        lat = float(place["geometry"]["location"]["lat"])
        lng = float(place["geometry"]["location"]["lng"])
        d_km = haversine_km(prefs.lat, prefs.lng, lat, lng)
        s_distance = normalize_distance_km(d_km)
        s_rating = normalize_rating(float(place.get("rating") or 0))
        s_price = normalize_price(safe_price_level(place))
        
        s_taste = taste_score(prefs.taste, place)

        s_diet = diet_score(prefs.diet, place)


        w = prefs.weights
        wsum = w.distance + w.rating + w.taste + w.price + w.diet
        if wsum <= 0:
            raise ValueError("Weights must sum to > 0")
        
        wd = w.distance / wsum; wr = w.rating / wsum; wt = w.taste / wsum; wp = w.price / wsum; wdi = w.diet / wsum

        final = wd*s_distance + wr*s_rating + wt*s_taste + wp*s_price + wdi*s_diet
        return {
            "place": place,
            "score": final,
            "components": {
                "distance": s_distance,
                "rating": s_rating,
                "price": s_price,
                "taste": s_taste,
                "diet": s_diet
            }
        }
    except Exception as e:
        print(f"❌ Error scoring place {place.get('name', 'Unknown')}: {e}")
        return None

def generate_fallback_recommendation(top_restaurants, prefs):
    """Generate a fallback recommendation when OpenAI is unavailable"""
    if not top_restaurants:
        return "No restaurants found matching your criteria."
    
    rec_text = "🍽️ Top Restaurant Recommendations\n\n"
    
    for i, restaurant in enumerate(top_restaurants, 1):
        name = restaurant.get('name', 'Unknown')
        rating = restaurant.get('rating', 'N/A')
        score = restaurant.get('score', 0)
        
        rec_text += f"{i}. {name} (Rating: {rating}/5, Match Score: {score:.2f})\n"
        
        # Add specific reasons based on preferences
        if prefs.taste and prefs.taste.lower() in name.lower():
            rec_text += f"   ✨ Great match for your '{prefs.taste}' preference!\n"
        if rating and isinstance(rating, (int, float)) and float(rating) >= 4.5:
            rec_text += f"   ⭐ Highly rated by customers!\n"
        rec_text += "\n"
        
    if prefs.taste:
        rec_text += f"💡 Looking for {prefs.taste}? Check out these top-scored options!\n"
    if prefs.diet:
        rec_text += f"🌱 We've considered your {prefs.diet} dietary preference in the ranking.\n"
        
    return rec_text

def google_places_nearby(lat, lng, radius_m=3000):
    """Google Places API with detailed debugging"""
    if not GOOGLE_API_KEY:
        raise HTTPException(status_code=500, detail="Google API key not configured")
    
    print(f"🔍 Searching for restaurants at {lat}, {lng} within {radius_m}m")
    
    url = "https://places.googleapis.com/v1/places:searchNearby"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_API_KEY,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.location,places.rating,places.priceLevel,places.types,places.id"
    }
    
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
    
    try:
        print(f"📡 Making request to Google Places API...")
        resp = requests.post(url, json=body, headers=headers, timeout=15.0)
        
        print(f"📡 Google API Response: {resp.status_code}")
        
        if resp.status_code != 200:
            print(f"❌ Google API Error: {resp.text}")
            raise HTTPException(
                status_code=502, 
                detail={
                    "error": "Google Places API failed",
                    "status_code": resp.status_code,
                    "response": resp.text[:500]
                }
            )
        
        data = resp.json()
        print(f"✅ Google API returned {len(data.get('places', []))} places")
        
        # Convert new API format to legacy format
        places = []
        for place in data.get("places", []):
            converted_place = {
                "name": place.get("displayName", {}).get("text", "Unknown"),
                "formatted_address": place.get("formattedAddress", "Unknown address"),
                "geometry": {
                    "location": {
                        "lat": place.get("location", {}).get("latitude", lat),
                        "lng": place.get("location", {}).get("longitude", lng)
                    }
                },
                "rating": place.get("rating", 0),
                "price_level": place.get("priceLevel", None),
                "types": place.get("types", []),
                "place_id": place.get("id", "")
            }
            places.append(converted_place)
            print(f"  📍 {converted_place['name']} - Rating: {converted_place.get('rating', 'N/A')}")
        
        return places
        
    except requests.exceptions.Timeout:
        print("❌ Google API timeout")
        raise HTTPException(status_code=502, detail="Google Places API timeout")
    except requests.exceptions.RequestException as e:
        print(f"❌ Request error: {e}")
        raise HTTPException(status_code=502, detail=f"Request failed: {str(e)}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=502, detail=f"Unexpected error: {str(e)}")

# --- Endpoints ---
@app.post("/recommend")
def recommend(prefs: Prefs, request: Request):
    try:
        # --- IP fallback before any API calls ---
        if prefs.lat is None or prefs.lng is None:
            ip = request.client.host
            prefs.lat, prefs.lng = get_location_from_ip(ip)
        
        print(f"🎯 New recommendation request: lat={prefs.lat}, lng={prefs.lng}")
        print(f"   Preferences: taste='{prefs.taste}', diet='{prefs.diet}'")
        
        # Get places from Google
        places = google_places_nearby(prefs.lat, prefs.lng, prefs.radius_m)
        
        if not places:
            return {
                "recommendation_text": "No restaurants found in your area. Try expanding your search radius.",
                "candidates": []
            }
        
        # Score places
        scored = []
        for p in places:
            score_result = score_place(p, prefs)
            if score_result:
                scored.append(score_result)
        
        if not scored:
            return {
                "recommendation_text": "Unable to score any restaurants. Please try again.",
                "candidates": []
            }

        scored_sorted = sorted(scored, key=lambda x: x["score"], reverse=True)
        top = scored_sorted[:6]

        # Build candidate list
        top_list = []
        for item in top:
            pl = item["place"]
            top_list.append({
                "name": pl.get("name"),
                "address": pl.get("formatted_address"),
                "rating": pl.get("rating"),
                "price_level": pl.get("price_level"),
                "score": round(item["score"], 4)
            })

        print(f"🏆 Top restaurants: {[c['name'] for c in top_list[:3]]}")

        # Generate recommendation (fallback to simple text if OpenAI fails)
        if OPENAI_CLIENT and len(top_list) > 0:
            try:
                prompt = f"""You are a friendly food recommendation assistant.
User preferences: taste='{prefs.taste}', diet='{prefs.diet}'.
Here are the top candidates:
{top_list[:3]}

Please provide a short, friendly recommendation of these 3 choices with brief reasons.
"""
                completion = OPENAI_CLIENT.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a helpful food recommendation assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=300,
                )
                recommendation_text = completion.choices[0].message.content
                print("✅ OpenAI recommendation generated")
            
            except Exception as e:
                print(f"⚠️  OpenAI error (using fallback): {e}")
                recommendation_text = generate_fallback_recommendation(top_list[:3], prefs)
        else:
            recommendation_text = generate_fallback_recommendation(top_list[:3], prefs)

        return {
            "recommendation_text": recommendation_text,
            "candidates": top_list
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Unexpected error in recommend endpoint: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    
@app.get("/")
def read_root():
    return {
        "message": "Food Recommender API is running!",
        "google_api": "configured" if GOOGLE_API_KEY else "missing",
        "openai_api": "configured" if OPENAI_API_KEY else "missing"
    }

@app.get("/test-google")
def test_google():
    """Test Google API directly"""
    try:
        places = google_places_nearby(40.7128, -74.0060, 1000)  # NYC test
        return {
            "status": "success",
            "places_found": len(places),
            "first_place": places[0] if places else None
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }
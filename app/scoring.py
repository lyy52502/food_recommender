import math
from typing import List
from .schemas import Prefs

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
    if price_level is None:
        return 0.5
    return 1.0 / (price_level + 1.0)

def taste_score(user_taste, place):
    if not user_taste:
        return 0.5
    t = user_taste.lower()
    name = (place.get("name") or "").lower()
    types = ",".join(place.get("types") or []).lower()
    tags = ",".join(place.get("cuisine_tags") or []).lower()
    if t in name or t in types or t in tags:
        return 1.0
    if any(tok in name or tok in types or tok in tags for tok in t.split()):
        return 0.7
    return 0.3

def diet_score(user_diet, place):
    if not user_diet:
        return 0.5
    ud = user_diet.lower()
    types = ",".join(place.get("types") or []).lower()
    tags = ",".join(place.get("cuisine_tags") or []).lower()
    if ud in types or ud in tags:
        return 1.0
    if f"{ud}-friendly" in tags or f"{ud}-friendly" in types:
        return 0.8
    return 0.0

def normalize_weights(weights: dict):
    sm = sum(weights.values())
    if sm <= 0:
        raise ValueError("Sum of weights must be > 0")
    return {k: v/sm for k, v in weights.items()}

def parse_place_shape(raw_place: dict):
    geometry = raw_place.get("geometry", {})
    location = geometry.get("location", {})
    lat = location.get("lat") or raw_place.get("lat") or raw_place.get("latitude")
    lng = location.get("lng") or raw_place.get("lng") or raw_place.get("longitude")
    return {
        "name": raw_place.get("name") or raw_place.get("title"),
        "formatted_address": raw_place.get("formatted_address") or raw_place.get("vicinity") or raw_place.get("address"),
        "geometry": {"location": {"lat": lat, "lng": lng}},
        "rating": raw_place.get("rating"),
        "price_level": raw_place.get("price_level") if "price_level" in raw_place else raw_place.get("price"),
        "types": raw_place.get("types") or raw_place.get("type") or [],
        "place_id": raw_place.get("place_id") or raw_place.get("id")
    }

def score_places_for_prefs(raw_places: List[dict], prefs: Prefs):
    user_lat = prefs.lat; user_lng = prefs.lng
    weights = prefs.weights.dict() if hasattr(prefs, 'weights') else prefs.get('weights')
    w = normalize_weights(weights)

    scored = []
    for rp in raw_places:
        p = parse_place_shape(rp)
        lat = p["geometry"]["location"]["lat"]
        lng = p["geometry"]["location"]["lng"]
        if lat is None or lng is None:
            continue
        d_km = haversine_km(user_lat, user_lng, lat, lng)
        s_distance = normalize_distance_km(d_km)
        s_rating = normalize_rating(p.get("rating", 0))
        s_price = normalize_price(p.get("price_level", None))
        s_taste = taste_score(prefs.taste, p)
        s_diet = diet_score(prefs.diet, p)
        final = w["distance"]*s_distance + w["rating"]*s_rating + w["taste"]*s_taste + w["price"]*s_price + w["diet"]*s_diet
        scored.append({"place": p, "score": final, "components": {"distance": s_distance, "rating": s_rating, "price": s_price, "taste": s_taste, "diet": s_diet}})

    scored_sorted = sorted(scored, key=lambda x: x["score"], reverse=True)
    return [{
        "name": s["place"]["name"],
        "address": s["place"]["formatted_address"],
        "score": round(s["score"], 6),
        "components": {k: round(v, 6) for k, v in s["components"].items()}
    } for s in scored_sorted]

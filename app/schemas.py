from pydantic import BaseModel

class Weights(BaseModel):
    distance: float = 0.2
    rating: float = 0.3
    taste: float = 0.2
    price: float = 0.2
    diet: float = 0.1

class Prefs(BaseModel):
    lat: float
    lng: float
    radius_m: int = 3000
    taste: str = ""
    diet: str = ""
    weights: Weights

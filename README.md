🍽️ Food Recommender System

A personalized restaurant recommendation system powered by FastAPI, Google Maps API, and OpenAI GPT.
Users can adjust weights (distance, rating, price, taste, diet) via an interactive web frontend, and the system automatically generates restaurant recommendations nearby.

🚀 Features

✅ Recommend restaurants nearby using Google Maps Places API
✅ Combine multiple criteria: distance, rating, price, taste, and diet preferences
✅ Weighted recommendation scoring system
✅ Natural language explanation of recommendations via OpenAI GPT
✅ Web frontend with sliders for real-time weight adjustment
✅ Location-aware (uses browser geolocation or IP fallback)

🏗️ System Architecture
 ┌────────────┐        ┌─────────────┐        ┌─────────────┐
 │   Frontend │  --->  │   FastAPI   │  --->  │ Google Maps │
 │ (HTML/JS)  │        │ (Backend)   │        │   API       │
 └────────────┘        │ + OpenAI    │        └─────────────┘
        ▲              └─────────────┘
        │
        └── Recommendations displayed with explanation


Frontend:

Simple HTML/CSS/JS app

Sliders for weights (distance, rating, taste, price, diet)

Fetches recommendations from backend

Displays top candidates

Backend (FastAPI):

/recommend endpoint for recommendation requests

Integrates with Google Maps Places API (fetch nearby restaurants)

Uses OpenAI GPT to generate natural-language recommendation summary

Supports location input (lat/lng) or automatic positioning

APIs Used:

Google Maps Places API → restaurant data (name, rating, price, photos, location)

OpenAI GPT API → natural language recommendations

⚙️ Installation
1. Clone repo
git clone https://github.com/your-username/food-recommender.git
cd food-recommender

2. Create environment
conda create -n foodrec python=3.10 -y
conda activate foodrec
pip install -r requirements.txt

3. Configure .env

Copy .env.example → .env and fill your keys:

GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

▶️ Usage
Start Backend (FastAPI)
uvicorn app.main:app --reload


✅ Runs on http://127.0.0.1:8000

Test backend:

curl http://127.0.0.1:8000


Response:

{
  "message": "Food Recommender API is running!",
  "google_api": "configured",
  "openai_api": "configured"
}

Start Frontend

From frontend folder:

cd frontend
python -m http.server 5500


✅ Open http://127.0.0.1:5500/index.html
 in your browser

📡 Example Request

POST /recommend

{
  "taste": "Italian",
  "diet": "Vegetarian",
  "radius_m": 3000,
  "weights": { "distance": 1, "rating": 2, "taste": 3, "price": 1, "diet": 2 },
  "lat": 59.8586,
  "lng": 17.6389
}


Response:

{
  "recommendation_text": "Based on your preferences, here are some great Italian vegetarian-friendly places nearby...",
  "candidates": [
    { "name": "BASTA - Italiensk Restaurang Uppsala", "rating": 4.3, "score": 8.9 },
    { "name": "MAX Burgers", "rating": 4.0, "score": 7.5 }
  ]
}

💡 Future Improvements

🌍 Interactive map view with Google Maps photos & location markers

📸 Show restaurant images in frontend using photo_reference from Google Places API

🔑 User authentication & favorites saving (via database, e.g. PostgreSQL)

📱 Mobile-friendly UI (React / Vue)

🎯 Advanced AI ranking with embeddings (taste similarity between restaurants & cuisines)

🏆 Credits

Google Maps Places API → restaurant data

OpenAI GPT → recommendation summaries

Built with FastAPI + Vanilla JS frontend


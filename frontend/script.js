let userLat = null;
let userLng = null;

// Debounce function
function debounce(func, wait) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

navigator.geolocation.getCurrentPosition(
    (pos) => {
        userLat = pos.coords.latitude;
        userLng = pos.coords.longitude;
        console.log(`Got location: ${userLat}, ${userLng}`);
        debouncedGetRecommendations();
    },
    (error) => {
        console.error('Geolocation failed:', error);
        // Set default location (Uppsala) if geolocation fails
        userLat = 59.8586;
        userLng = 17.6389;
        debouncedGetRecommendations();
    }
);

// Fetch and display restaurants
async function getRecommendations() {
    const taste = document.getElementById('taste').value;
    const diet = document.getElementById('diet').value;
    const radius = parseInt(document.getElementById('radius').value);

    const weights = {
        distance: parseFloat(document.getElementById('weight-distance').value),
        rating: parseFloat(document.getElementById('weight-rating').value),
        taste: parseFloat(document.getElementById('weight-taste').value),
        price: parseFloat(document.getElementById('weight-price').value),
        diet: parseFloat(document.getElementById('weight-diet').value)
    };

    const payload = { 
        taste, diet, radius_m: radius, weights,
        lat: userLat, lng: userLng
    };

    try {
        const response = await fetch('http://127.0.0.1:8000/recommend', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) throw new Error(`HTTP error ${response.status}`);
        const data = await response.json();

        const container = document.getElementById('restaurants-container');
        container.innerHTML = '';

        data.candidates.forEach(c => {
            const photoUrl = c.photo_ref 
                ? `https://maps.googleapis.com/maps/api/place/photo?maxwidth=400&photoreference=${c.photo_ref}&key=YOUR_GOOGLE_API_KEY`
                : 'https://via.placeholder.com/400x200?text=No+Image';

            const card = document.createElement('div');
            card.className = 'col-md-4 mb-3';
            card.innerHTML = `
                <div class="card h-100">
                    <img src="${photoUrl}" class="card-img-top" alt="${c.name}">
                    <div class="card-body">
                        <h5 class="card-title">${c.name}</h5>
                        <p class="card-text">Rating: ${c.rating} ⭐</p>
                        <p class="card-text">Address: ${c.address}</p>
                        <p class="card-text">Score: ${c.score}</p>
                    </div>
                </div>
            `;
            container.appendChild(card);
        });

    } catch (err) {
        console.error(err);
        document.getElementById('restaurants-container').innerHTML =
            '<p class="text-danger">Failed to fetch recommendations.</p>';
    }
}

const debouncedGetRecommendations = debounce(getRecommendations, 500);

// Event listeners
document.querySelectorAll('#taste, #diet, #radius, #weight-distance, #weight-rating, #weight-taste, #weight-price, #weight-diet')
    .forEach(el => el.addEventListener('input', debouncedGetRecommendations));

document.getElementById('get-recommendations').addEventListener('click', getRecommendations);


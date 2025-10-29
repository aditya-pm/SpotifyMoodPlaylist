document.getElementById("login-btn").addEventListener("click", function () {
    window.location.href = "/login"; // Redirect to the FastAPI login endpoint
});

document.getElementById("generate-playlist-btn").addEventListener("click", function () {
    const userInput = document.getElementById("emotion-input").value;
    const accessToken = localStorage.getItem("spotify_access_token"); // Retrieve token

    if (!accessToken) {
        alert("Please log in to Spotify first.");
        return;
    }

    if (userInput.trim() === "") {
        alert("Please enter a mood/feeling.");
        return;
    }

    fetch(`/generate-playlist/?user_input=${encodeURIComponent(userInput)}`, {
        headers: { "Authorization": `Bearer ${accessToken}` } // Send token in request
    })
        .then(response => response.json())
        .then(data => {
            if (data.playlist_url) {
                document.getElementById("playlist-section").classList.remove("hidden");
                document.getElementById("playlist-message").innerText = `Playlist based on your mood: ${data.genre}`;
                document.getElementById("playlist-links").innerHTML = `<a href="${data.playlist_url}" target="_blank">Listen to your playlist</a>`;
            } else {
                alert("No playlist generated.");
            }
        })
        .catch(error => {
            console.error("Error generating playlist:", error);
            alert("There was an error generating the playlist.");
        });
});

// Function to get query parameters from URL
function getQueryParam(param) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(param);
}

// Get access token from URL and store in localStorage
const accessToken = getQueryParam("access_token");
if (accessToken) {
    localStorage.setItem("spotify_access_token", accessToken);
    window.history.replaceState({}, document.title, "/static/index.html"); // Clean URL
}


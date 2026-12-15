// Shows what the leaf color found in the photo means and how to care for the plant.
// Opened as care-guide.html?image_id=...&color=... (the color can also come from /results/<image_id>).
// GET /leaf-colors/<color> answers one entry from leaf_colors: { color, label, status, meaning, tips }.

const statusMessage = document.querySelector("#guide-status");
const resultCard = document.querySelector("#result-card");
const swatch = document.querySelector("#color-swatch");
const colorLabel = document.querySelector("#color-label");
const healthBadge = document.querySelector("#health-badge");
const meaning = document.querySelector("#color-meaning");
const tipsList = document.querySelector("#care-tips");

const params = new URLSearchParams(window.location.search);
const imageId = params.get("image_id")?.trim();

// leaf shape colors for each entry in leaf_colors.json
const swatchColors = {
    dark_green: "#2f6b2c",
    pale_green: "#a9cf8c",
    yellow: "#e3c341",
    brown: "#7b5130",
    brown_tips: "linear-gradient(135deg, #6b9a5b 60%, #7b5130 60%)",
    black_spots: "radial-gradient(circle at 35% 40%, #1f1f1f 12%, transparent 13%), radial-gradient(circle at 65% 65%, #1f1f1f 10%, transparent 11%), #6b9a5b",
};
const statusText = {
    healthy: "Healthy",
    warning: "Needs attention",
    critical: "Act now",
};

function showError(message) {
    statusMessage.textContent = message;
    resultCard.hidden = true;
}

async function getJson(url) {
    const response = await fetch(url);
    if (!response.ok) {
        const error = new Error("Request failed");
        error.status = response.status;
        throw error;
    }
    return response.json();
}

async function findColor() {
    const fromLink = params.get("color")?.trim();
    if (fromLink) return fromLink;
    if (!imageId) return null;

    const result = await getJson(`/results/${encodeURIComponent(imageId)}`);
    return result.status === "done" ? result.leaf_color : null;
}

function showGuide(entry) {
    swatch.style.background = swatchColors[entry.color] || swatchColors.dark_green;
    colorLabel.textContent = entry.label;
    healthBadge.textContent = statusText[entry.status] || entry.status;
    healthBadge.className = `health-badge ${entry.status}`;
    meaning.textContent = entry.meaning;
    tipsList.replaceChildren(...entry.tips.map(tip => {
        const item = document.createElement("li");
        item.textContent = tip;
        return item;
    }));

    statusMessage.textContent = entry.status === "healthy"
        ? "Good news, your plant looks healthy."
        : "Here's what your plant needs.";
    resultCard.hidden = false;
}

async function loadGuide() {
    try {
        const color = await findColor();
        if (!color) {
            showError("We don't have a result for this photo yet. Scan your leaf again.");
            return;
        }
        const entry = await getJson(`/leaf-colors/${encodeURIComponent(color)}`);
        showGuide(entry);
    } catch (error) {
        showError(error.status === 404
            ? "We don't have care tips for that leaf color yet. Try another photo."
            : "Could not load your care guide. Refresh the page to try again.");
    }
}

loadGuide();

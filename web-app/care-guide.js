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
const patternSection = document.querySelector("#pattern-section");
const detectedPatterns = document.querySelector("#detected-patterns");

const params = new URLSearchParams(window.location.search);
const imageId = params.get("image_id")?.trim();
const photoPreview = document.querySelector("#photo-preview");
const uploadedPhoto = document.querySelector("#uploaded-photo");

if (imageId) {
    uploadedPhoto.onload = () => {
        photoPreview.hidden = false;
    };

    uploadedPhoto.src = `/photo/${encodeURIComponent(imageId)}`;
}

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

async function findColors() {
    if (!imageId) {
        const color = params.get("color")?.trim();
        return color ? [color] : [];
    }

    const result = await getJson(
        `/results/${encodeURIComponent(imageId)}`
    );

    if (result.status !== "done") {
        return [];
    }

    const colors = [
        result.base_color || result.leaf_color,
        ...(result.additional_colors || []),
        ...(result.patterns || [])
    ];

    return [...new Set(colors.filter(Boolean))];
}

function showGuide(entries) {
    const entry = entries[0];

    // Display the dominant leaf color.
    swatch.style.background =
        swatchColors[entry.color] || swatchColors.dark_green;

    colorLabel.textContent = entry.label;
    meaning.textContent = entry.meaning;

    // Determine the overall health status.
    const severity = {
        healthy: 0,
        warning: 1,
        critical: 2
    };

    let overallStatus = entry.status;

    for (const condition of entries) {
        if (severity[condition.status] > severity[overallStatus]) {
            overallStatus = condition.status;
        }
    }

    healthBadge.textContent = entry.status === "healthy"
        ? "Normal color"
        : statusText[entry.status];

    healthBadge.className = `health-badge ${entry.status}`;

    if (entry.status === "healthy" && overallStatus !== "healthy") {
        meaning.textContent =
            "This leaf color is generally associated with healthy tissue.";
    }

    // Display additional discoloration patterns.
    detectedPatterns.replaceChildren();

    for (const pattern of entries.slice(1)) {
        const item = document.createElement("div");
        item.className = "pattern-item";

        const top = document.createElement("div");
        top.className = "pattern-top";

        const patternSwatch = document.createElement("span");
        patternSwatch.className = "color-swatch";
        patternSwatch.style.background = swatchColors[pattern.color];

        const label = document.createElement("h2");
        label.textContent = pattern.label;

        const description = document.createElement("p");
        description.className = "meaning";
        description.textContent = pattern.meaning;

        const badge = document.createElement("span");

        badge.className = `health-badge ${pattern.status}`;
        badge.textContent = statusText[pattern.status];

        top.append(patternSwatch, label, badge);
        item.append(top, description);

        detectedPatterns.appendChild(item);
    }

    patternSection.hidden = entries.length <= 1;

    // Prioritize care tips for abnormal conditions.
    const concerns = entries.filter(
        condition => condition.status !== "healthy"
    );

    const relevantEntries = concerns.length > 0
        ? concerns
        : entries;

    const tips = new Set();

    for (const condition of relevantEntries) {
        for (const tip of condition.tips) {
            tips.add(tip);
        }
    }

    tipsList.replaceChildren();

    for (const tip of tips) {
        const item = document.createElement("li");
        item.textContent = tip;
        tipsList.appendChild(item);
    }

    statusMessage.textContent = overallStatus === "healthy"
        ? "Good news, your plant looks healthy."
        : "Here's what your plant needs.";

    resultCard.hidden = false;
}

async function loadGuide() {
    try {
        const colors = await findColors();

        if (colors.length === 0) {
            showError(
                "We don't have a result for this photo yet. Scan your leaf again."
            );
            return;
        }

        const entries = await Promise.all(
            colors.map(color =>
                getJson(`/leaf-colors/${encodeURIComponent(color)}`)
            )
        );

        showGuide(entries);

    } catch (error) {
        showError(error.status === 404
            ? "We don't have care tips for that leaf color yet. Try another photo."
            : "Could not load your care guide. Refresh the page to try again.");
    }
}

loadGuide();
// Waits for the leaf color analysis of an uploaded photo, then opens the care guide.
// The scanner sends us here as waiting.html?image_id=...
// GET /results/<image_id> answers { status: "pending" | "done" | "failed", leaf_color }.

const title = document.querySelector("#waiting-title");
const statusMessage = document.querySelector("#waiting-status");
const card = document.querySelector(".waiting-card");
const retryButton = document.querySelector("#retry");
const scanAgainLink = document.querySelector("#scan-again");

const params = new URLSearchParams(window.location.search);
const imageId = params.get("image_id")?.trim();

const pollEvery = 2000;
const giveUpAfter = 90000;
const tips = [
    "Looking at the color of your leaf.",
    "Comparing it with healthy leaves.",
    "Getting your care tips ready.",
];

let timer = null;
let startedAt = 0;
let tipIndex = 0;

function showProblem(heading, message, canRetry) {
    window.clearTimeout(timer);
    card.classList.add("failed");
    title.textContent = heading;
    statusMessage.textContent = message;
    retryButton.hidden = !canRetry;
    scanAgainLink.hidden = false;
}

function openCareGuide(result) {
    const query = new URLSearchParams({ image_id: imageId });
    if (result.leaf_color) query.set("color", result.leaf_color);
    window.location.assign(`care-guide.html?${query}`);
}

async function checkResult() {
    if (Date.now() - startedAt > giveUpAfter) {
        showProblem(
            "This is taking longer than usual",
            "Your photo is still being checked. You can keep waiting or try another photo.",
            true,
        );
        return;
    }

    try {
        const response = await fetch(`/results/${encodeURIComponent(imageId)}`);
        if (response.status === 404) {
            showProblem("We couldn't find that photo", "Upload your plant photo again.", false);
            return;
        }
        if (!response.ok) throw new Error("Result check failed");

        const result = await response.json();
        if (result.status === "done") {
            openCareGuide(result);
            return;
        }
        if (result.status === "failed") {
            showProblem(
                "We couldn't read that leaf",
                "Try a clearer photo of one leaf in good light.",
                false,
            );
            return;
        }
    } catch {
        // a dropped request is retried on the next round
    }

    tipIndex = (tipIndex + 1) % tips.length;
    statusMessage.textContent = tips[tipIndex];
    timer = window.setTimeout(checkResult, pollEvery);
}

function startWaiting() {
    card.classList.remove("failed");
    title.textContent = "Checking your plant…";
    statusMessage.textContent = tips[0];
    retryButton.hidden = true;
    scanAgainLink.hidden = true;
    tipIndex = 0;
    startedAt = Date.now();
    checkResult();
}

retryButton.addEventListener("click", startWaiting);
window.addEventListener("pagehide", () => window.clearTimeout(timer));

if (imageId) {
    startWaiting();
} else {
    showProblem("No photo to check", "Take or choose a plant photo first.", false);
}

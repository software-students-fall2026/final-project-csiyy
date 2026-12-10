const camera = document.querySelector("#camera");
const photoPreview = document.querySelector("#photo-preview");
const placeholder = document.querySelector("#camera-placeholder");
const statusMessage = document.querySelector("#scanner-status");
const plantLabel = document.querySelector("#plant-label");
const enableButton = document.querySelector("#enable-camera");
const takeButton = document.querySelector("#take-photo");
const retakeButton = document.querySelector("#retake");
const useButton = document.querySelector("#use-photo");

const profile = new URLSearchParams(window.location.search);
const profileFields = [
    "plant_id", "plant_name", "species", "location", "watering", "sunlight",
    "fertilizer", "concerns",
];
const plantName = profile.get("plant_name")?.trim();
if (plantName) {
    plantLabel.textContent = plantName;
    plantLabel.hidden = false;
}

let stream = null;
let photo = null;
let photoUrl = null;
let cameraRequest = 0;
let upload = null;

function show(state, message) {
    const live = state === "live" || state === "capturing";
    const reviewing = state === "review" || state === "uploading";
    const uploading = state === "uploading";

    statusMessage.textContent = message;
    camera.hidden = !live;
    photoPreview.hidden = !reviewing;
    placeholder.hidden = live || reviewing;
    enableButton.hidden = state !== "idle" && state !== "starting";
    enableButton.disabled = state === "starting";
    takeButton.hidden = !live;
    takeButton.disabled = state !== "live";
    retakeButton.hidden = !reviewing;
    useButton.hidden = !reviewing;
    retakeButton.disabled = uploading;
    useButton.disabled = uploading;
}

function stopCamera() {
    const current = stream;
    stream = null;
    camera.srcObject = null;
    current?.getTracks().forEach(track => track.stop());
}

function clearPhoto() {
    if (photoUrl) URL.revokeObjectURL(photoUrl);
    photoPreview.removeAttribute("src");
    photoUrl = null;
    photo = null;
}

function cameraError(message) {
    stopCamera();
    show(photo ? "review" : "idle", message);
    (photo ? retakeButton : enableButton).focus();
}

async function startCamera() {
    if (!navigator.mediaDevices?.getUserMedia) {
        cameraError("Camera access requires HTTPS or localhost in a supported browser.");
        return;
    }

    const request = ++cameraRequest;
    show("starting", "Waiting for camera access…");
    try {
        const current = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: { ideal: "environment" } },
            audio: false,
        });
        if (request !== cameraRequest) {
            current.getTracks().forEach(track => track.stop());
            return;
        }

        stream = current;
        for (const track of current.getVideoTracks()) {
            track.addEventListener("ended", () => {
                if (stream !== current) return;
                cameraRequest++;
                cameraError("Camera disconnected. Reconnect it and try again.");
            }, { once: true });
        }
        camera.srcObject = current;
        await camera.play();
        if (request !== cameraRequest) return;

        clearPhoto();
        show("live", "Frame the leaf, then select Take Photo.");
        takeButton.focus();
    } catch (error) {
        if (request !== cameraRequest) return;
        if (error.name === "NotAllowedError") {
            cameraError("Camera access was denied. Allow access in your browser and try again.");
        } else if (error.name === "NotFoundError") {
            cameraError("No camera was found. Connect a camera and try again.");
        } else {
            cameraError("Could not start the camera. Close other apps using it and try again.");
        }
    }
}

function takePhoto() {
    if (!camera.videoWidth || !camera.videoHeight) {
        show("live", "The camera is still getting ready. Try again.");
        return;
    }

    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 1280 / Math.max(camera.videoWidth, camera.videoHeight));
    canvas.width = Math.max(1, Math.round(camera.videoWidth * scale));
    canvas.height = Math.max(1, Math.round(camera.videoHeight * scale));
    const context = canvas.getContext("2d");
    if (!context) {
        show("live", "Could not capture a photo in this browser.");
        return;
    }

    const request = cameraRequest;
    show("capturing", "Taking photo…");
    context.drawImage(camera, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(image => {
        if (request !== cameraRequest) return;
        if (!image) {
            show("live", "Could not take the photo. Try again.");
            takeButton.focus();
            return;
        }

        stopCamera();
        photo = image;
        photoUrl = URL.createObjectURL(image);
        photoPreview.src = photoUrl;
        show("review", "Review your plant photo.");
        useButton.focus();
    }, "image/jpeg", 0.9);
}

async function uploadPhoto() {
    if (!photo || upload) return;
    const controller = new AbortController();
    upload = controller;
    const data = new FormData();
    data.append("photo", photo, "plant.jpg");
    for (const field of profileFields) {
        for (const value of profile.getAll(field)) data.append(field, value);
    }

    show("uploading", "Uploading your plant photo…");
    try {
        const response = await fetch("/upload", {
            method: "POST",
            body: data,
            signal: controller.signal,
        });
        if (!response.ok) throw new Error("Upload failed");
        const { image_id: imageId } = await response.json();
        if (typeof imageId !== "string" || !imageId) throw new Error("Missing image ID");
        if (controller.signal.aborted) return;

        const query = new URLSearchParams({ image_id: imageId });
        window.location.assign(`waiting.html?${query}`);
    } catch {
        if (controller.signal.aborted) return;
        show("review", "Could not upload your photo. Select Use Photo to try again.");
        useButton.focus();
    } finally {
        if (upload === controller) upload = null;
    }
}

enableButton.addEventListener("click", startCamera);
takeButton.addEventListener("click", takePhoto);
retakeButton.addEventListener("click", startCamera);
useButton.addEventListener("click", uploadPhoto);
window.addEventListener("pagehide", () => {
    cameraRequest++;
    upload?.abort();
    upload = null;
    stopCamera();
    clearPhoto();
    show("idle", "Turn on your camera to begin.");
});

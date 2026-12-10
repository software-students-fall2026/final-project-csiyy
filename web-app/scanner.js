const camera = document.querySelector("#camera");
const photoPreview = document.querySelector("#photo-preview");
const placeholder = document.querySelector("#camera-placeholder");
const statusMessage = document.querySelector("#scanner-status");
const plantLabel = document.querySelector("#plant-label");
const enableButton = document.querySelector("#enable-camera");
const takeButton = document.querySelector("#take-photo");
const retakeButton = document.querySelector("#retake");
const chooseButton = document.querySelector("#choose-photo");
const fileInput = document.querySelector("#plant-file");
const useButton = document.querySelector("#use-photo");
const acceptedTypes = new Set(["image/jpeg", "image/png", "image/webp"]);
const maxFileSize = 10 * 1024 * 1024;
const startMessage = "Turn on your camera or choose a plant photo.";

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
    chooseButton.hidden = state !== "idle" && state !== "review";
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
            cameraError("Camera access was denied. Allow access in your browser or choose a photo.");
        } else if (error.name === "NotFoundError") {
            cameraError("No camera was found. Connect a camera or choose a photo.");
        } else {
            cameraError("Could not start the camera. Close other apps using it and try again.");
        }
    }
}

function encodePhoto(source, width, height) {
    const canvas = document.createElement("canvas");
    const scale = Math.min(1, 1280 / Math.max(width, height));
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Could not prepare the photo");

    context.drawImage(source, 0, 0, canvas.width, canvas.height);
    return new Promise((resolve, reject) => {
        canvas.toBlob(image => {
            if (image) resolve(image);
            else reject(new Error("Could not encode the photo"));
        }, "image/jpeg", 0.9);
    });
}

function reviewPhoto(image) {
    stopCamera();
    clearPhoto();
    photo = image;
    photoUrl = URL.createObjectURL(image);
    photoPreview.src = photoUrl;
    show("review", "Review your plant photo.");
    useButton.focus();
}

async function takePhoto() {
    if (!camera.videoWidth || !camera.videoHeight) {
        show("live", "The camera is still getting ready. Try again.");
        return;
    }

    const request = cameraRequest;
    show("capturing", "Taking photo…");
    try {
        const image = await encodePhoto(camera, camera.videoWidth, camera.videoHeight);
        if (request === cameraRequest) reviewPhoto(image);
    } catch {
        if (request !== cameraRequest) return;
        show("live", "Could not take the photo. Try again.");
        takeButton.focus();
    }
}

async function loadPhotoFile() {
    const file = fileInput.files[0];
    fileInput.value = "";
    if (!file) return;
    if (!acceptedTypes.has(file.type) || !file.size || file.size > maxFileSize) {
        show(photo ? "review" : "idle", "Choose a JPEG, PNG, or WebP photo up to 10 MB.");
        chooseButton.focus();
        return;
    }

    const request = ++cameraRequest;
    show("reading", "Preparing your photo…");
    try {
        const bitmap = await createImageBitmap(file);
        try {
            const image = await encodePhoto(bitmap, bitmap.width, bitmap.height);
            if (request === cameraRequest) reviewPhoto(image);
        } finally {
            bitmap.close();
        }
    } catch {
        if (request !== cameraRequest) return;
        show(photo ? "review" : "idle", "Could not open that photo. Choose a different file.");
        chooseButton.focus();
    }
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
chooseButton.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", loadPhotoFile);
useButton.addEventListener("click", uploadPhoto);
window.addEventListener("pagehide", () => {
    cameraRequest++;
    upload?.abort();
    upload = null;
    stopCamera();
    clearPhoto();
    show("idle", startMessage);
});

const video = document.querySelector("#camera");
const canvas = document.querySelector("#snapshot");
const captureButton = document.querySelector("#captureBtn");
const capturedImageInput = document.querySelector("#capturedImage");

// Request camera access
navigator.mediaDevices.getUserMedia({ video: true })
  .then(stream => {
    video.srcObject = stream;
  })
  .catch(err => {
    console.error("Camera error:", err);
    alert("Could not access the camera. Please allow permission.");
  });

// Capture snapshot
captureButton.addEventListener("click", () => {
  const context = canvas.getContext("2d");
  context.drawImage(video, 0, 0, canvas.width, canvas.height);
  capturedImageInput.value = canvas.toDataURL("image/png");
  alert("Face captured successfully!");
});

/// capture_eye.js - works for signup and login pages
document.addEventListener("DOMContentLoaded", function () {
  const faceVideo = document.querySelector("#cameraFace");
  const eyeVideo = document.querySelector("#cameraEye");
  const faceCanvas = document.querySelector("#snapshotFace");
  const eyeCanvas = document.querySelector("#snapshotEye");
  const faceInput = document.querySelector("#capturedFace");
  const eyeInput = document.querySelector("#capturedEye");
  const captureFaceBtn = document.querySelector("#captureFaceBtn");
  const captureEyeBtn = document.querySelector("#captureEyeBtn");

  // get camera
  navigator.mediaDevices.getUserMedia({ video: true, audio: false })
    .then(stream => {
      if (faceVideo) faceVideo.srcObject = stream;
      if (eyeVideo) eyeVideo.srcObject = stream;
    })
    .catch(err => {
      console.error("Camera error:", err);
      alert("Camera access blocked or unavailable. Allow camera and refresh.");
    });

  function captureToInput(videoEl, canvasEl, inputEl) {
    if (!videoEl || !canvasEl || !inputEl) return;
    const ctx = canvasEl.getContext("2d");
    canvasEl.width = canvasEl.width || videoEl.videoWidth || 300;
    canvasEl.height = canvasEl.height || videoEl.videoHeight || 200;
    ctx.drawImage(videoEl, 0, 0, canvasEl.width, canvasEl.height);
    const data = canvasEl.toDataURL("image/jpeg", 0.9);
    inputEl.value = data;
  }

  if (captureFaceBtn) {
    captureFaceBtn.addEventListener("click", () => {
      captureToInput(faceVideo, faceCanvas, faceInput);
      alert("Face captured! Now capture eyes (or both together).");
    });
  }

  if (captureEyeBtn) {
    captureEyeBtn.addEventListener("click", () => {
      captureToInput(eyeVideo, eyeCanvas, eyeInput);
      alert("Eyes captured!");
    });
  }
});
(() => {
  const fileInput = document.getElementById("image");
  const previewWrap = document.getElementById("previewWrap");
  const preview = document.getElementById("imagePreview");
  const clearButton = document.getElementById("clearImage");

  if (fileInput && previewWrap && preview) {
    let previewUrl = null;
    fileInput.addEventListener("change", () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) {
        previewWrap.hidden = true;
        preview.removeAttribute("src");
        return;
      }
      if (!["image/jpeg", "image/png"].includes(file.type)) {
        fileInput.value = "";
        previewWrap.hidden = true;
        window.alert("Please choose a JPG, JPEG, or PNG image.");
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        fileInput.value = "";
        previewWrap.hidden = true;
        window.alert("Please choose an image smaller than 5 MB.");
        return;
      }
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);
      preview.src = previewUrl;
      previewWrap.hidden = false;
    });
    if (clearButton) {
      clearButton.addEventListener("click", () => {
        fileInput.value = "";
        previewWrap.hidden = true;
        preview.removeAttribute("src");
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        previewUrl = null;
      });
    }
  }

  const uploadForm = document.querySelector(".upload-panel form");
  const analyzeButton = document.getElementById("analyzeButton");
  const analyzeButtonText = document.getElementById("analyzeButtonText");
  if (uploadForm && analyzeButton && analyzeButtonText) {
    uploadForm.addEventListener("submit", () => {
      analyzeButton.disabled = true;
      analyzeButtonText.textContent = "Checking image...";
    });
  }

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
})();

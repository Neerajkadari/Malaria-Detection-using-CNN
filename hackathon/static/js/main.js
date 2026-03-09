document.addEventListener('DOMContentLoaded', function() {
    // File Upload / Drag & Drop Logic
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const analyzeBtn = document.getElementById('analyze-btn');
    const uploadForm = document.getElementById('upload-form');
    const loadingSpinner = document.getElementById('loading-spinner');
    const imagePreview = document.getElementById('image-preview');

    if (dropZone && fileInput) {
        dropZone.addEventListener('click', () => {
             fileInput.click();
        });

        dropZone.addEventListener('dragover', (e) => {
             e.preventDefault();
             dropZone.classList.add('dragover');
        });

        dropZone.addEventListener('dragleave', () => {
             dropZone.classList.remove('dragover');
        });

        dropZone.addEventListener('drop', (e) => {
             e.preventDefault();
             dropZone.classList.remove('dragover');
             
             if (e.dataTransfer.files.length) {
                 fileInput.files = e.dataTransfer.files;
                 handleFile(fileInput.files[0]);
             }
        });

        fileInput.addEventListener('change', () => {
             if (fileInput.files.length) {
                 handleFile(fileInput.files[0]);
             }
        });
    }

    if(uploadForm) {
        uploadForm.addEventListener('submit', function() {
            analyzeBtn.disabled = true;
            loadingSpinner.classList.remove('d-none');
            analyzeBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Analyzing...';
        });
    }

    function handleFile(file) {
         if (file && file.type.startsWith('image/')) {
             analyzeBtn.disabled = false;
             
             // Show Image Preview
             const reader = new FileReader();
             reader.onload = function(e) {
                 imagePreview.src = e.target.result;
                 imagePreview.classList.remove('d-none');
                 dropZone.querySelector('p').classList.add('d-none'); // hide the instruction text
                 dropZone.style.padding = "1rem";
             };
             reader.readAsDataURL(file);
         } else {
             analyzeBtn.disabled = true;
             imagePreview.classList.add('d-none');
             dropZone.querySelector('p').classList.remove('d-none');
             alert("Please upload a valid image file.");
         }
    }
});

document.addEventListener("DOMContentLoaded", function () {
    console.log("Fixly application loaded successfully!");

    const forms = document.querySelectorAll("form");

    forms.forEach(function (form) {
        form.addEventListener("submit", function () {
            const button = form.querySelector('button[type="submit"]');

            if (button) {
                button.disabled = true;
                button.textContent = "Processing...";
            }
        });
    });
});
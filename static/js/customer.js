/*
=========================================
Customer Portal
WeighCare
=========================================
*/

document.addEventListener("DOMContentLoaded", () => {

    initializeSearch();

    initializeFilePreview();

    initializeDeleteConfirmation();

    initializeCopyButtons();

    initializeAutoHideAlerts();

});


/* =========================================
   Search Filter
========================================= */

function initializeSearch() {

    const searchInput = document.getElementById("searchInput");

    if (!searchInput) return;

    searchInput.addEventListener("keyup", function () {

        const value = this.value.toLowerCase();

        document.querySelectorAll("tbody tr").forEach(row => {

            row.style.display =
                row.innerText.toLowerCase().includes(value)
                ? ""
                : "none";

        });

    });

}


/* =========================================
   File Preview
========================================= */

function initializeFilePreview() {

    const input = document.getElementById("file");

    if (!input) return;

    input.addEventListener("change", function () {

        const preview = document.getElementById("filePreview");

        if (!preview) return;

        preview.innerHTML = "";

        Array.from(this.files).forEach(file => {

            const item = document.createElement("div");

            item.className = "file-item";

            item.innerHTML = `

                <i class="fa-solid fa-file"></i>

                ${file.name}

                <small>
                    (${(file.size / 1024).toFixed(1)} KB)
                </small>

            `;

            preview.appendChild(item);

        });

    });

}


/* =========================================
   Delete Confirmation
========================================= */

function initializeDeleteConfirmation() {

    document.querySelectorAll(".delete-btn").forEach(button => {

        button.addEventListener("click", function (event) {

            if (!confirm("Are you sure you want to delete this item?")) {

                event.preventDefault();

            }

        });

    });

}


/* =========================================
   Copy Text Button
========================================= */

function initializeCopyButtons() {

    document.querySelectorAll(".copy-btn").forEach(button => {

        button.addEventListener("click", function () {

            navigator.clipboard.writeText(

                this.dataset.copy

            );

            const original = this.innerHTML;

            this.innerHTML =
                '<i class="fa-solid fa-check"></i> Copied';

            setTimeout(() => {

                this.innerHTML = original;

            }, 1500);

        });

    });

}


/* =========================================
   Auto Hide Flash Messages
========================================= */

function initializeAutoHideAlerts() {

    document.querySelectorAll(".flash").forEach(alert => {

        setTimeout(() => {

            alert.style.opacity = "0";

            setTimeout(() => {

                alert.remove();

            }, 400);

        }, 3500);

    });

}
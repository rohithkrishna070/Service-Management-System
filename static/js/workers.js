/*
=========================================
Workers Module
WeighCare Service Management System
=========================================
*/

document.addEventListener("DOMContentLoaded", () => {

    initializeWorkerForm();

    initializeDeleteConfirmation();

    preventDoubleSubmit();

});


/*
=========================================
Phone Number Validation
=========================================
*/

function initializeWorkerForm() {

    const form = document.getElementById("workerForm");

    if (!form) return;

    form.addEventListener("submit", function (event) {

        const phone = form.querySelector('input[name="phone"]');

        if (phone) {

            phone.value = phone.value.replace(/\D/g, "");

            if (phone.value.length !== 10) {

                alert("Phone number must contain exactly 10 digits.");

                phone.focus();

                event.preventDefault();

                return;

            }

        }

    });

}


/*
=========================================
Delete Confirmation
=========================================
*/

function initializeDeleteConfirmation() {

    document.querySelectorAll(".delete-worker").forEach(button => {

        button.addEventListener("click", function (event) {

            const confirmDelete = confirm(
                "Are you sure you want to delete this worker?"
            );

            if (!confirmDelete) {

                event.preventDefault();

            }

        });

    });

}


/*
=========================================
Prevent Double Form Submission
=========================================
*/

function preventDoubleSubmit() {

    document.querySelectorAll("form").forEach(form => {

        form.addEventListener("submit", function () {

            const submitButton = form.querySelector(
                'button[type="submit"], input[type="submit"]'
            );

            if (!submitButton) return;

            submitButton.disabled = true;

            submitButton.innerHTML =
                '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';

        });

    });

}
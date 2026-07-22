/*
=========================================
Annual Stamping Module
WeighCare Service Management System
=========================================
*/

document.addEventListener("DOMContentLoaded", () => {

    initializeStampingForm();

    autoCalculateNextDue();

    preventDoubleSubmit();

});


/*
=========================================
Stamping Form Validation
=========================================
*/

function initializeStampingForm() {

    const form = document.getElementById("stampingForm");

    if (!form) return;

    form.addEventListener("submit", function (event) {

        const customer = document.getElementById("customer_id");
        const lastStamp = document.getElementById("last_stamp_date");
        const nextDue = document.getElementById("next_due_date");

        if (customer && customer.value === "") {

            alert("Please select a customer.");

            customer.focus();

            event.preventDefault();

            return;

        }

        if (lastStamp && nextDue) {

            const last = new Date(lastStamp.value);
            const next = new Date(nextDue.value);

            if (next <= last) {

                alert("Next due date must be after the last stamping date.");

                nextDue.focus();

                event.preventDefault();

                return;

            }

        }

    });

}


/*
=========================================
Automatically Set Next Due Date
=========================================
*/

function autoCalculateNextDue() {

    const lastStamp = document.getElementById("last_stamp_date");
    const nextDue = document.getElementById("next_due_date");

    if (!lastStamp || !nextDue) return;

    lastStamp.addEventListener("change", function () {

        if (this.value === "") return;

        const date = new Date(this.value);

        date.setFullYear(date.getFullYear() + 1);

        nextDue.value = date.toISOString().split("T")[0];

    });

}


/*
=========================================
Prevent Double Submit
=========================================
*/

function preventDoubleSubmit() {

    document.querySelectorAll("form").forEach(form => {

        form.addEventListener("submit", function () {

            const button = form.querySelector(
                'button[type="submit"]'
            );

            if (!button) return;

            button.disabled = true;

            button.innerHTML =
                '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';

        });

    });

}
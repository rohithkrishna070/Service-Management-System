/*
=========================================
Requests Module
WeighCare Service Management System
=========================================
*/

document.addEventListener("DOMContentLoaded", () => {

    initializeRequestForm();

    initializeFileUpload();

    initializeCharacterCounter();

    preventDoubleSubmit();

});


/*
=========================================
Request Form Validation
=========================================
*/

function initializeRequestForm() {

    const form = document.getElementById("requestForm");

    if (!form) return;

    form.addEventListener("submit", function (event) {

        const phone = form.querySelector('input[name="phone"]');

        const description = form.querySelector("textarea");

        if (phone) {

            phone.value = phone.value.replace(/\D/g, "");

            if (phone.value.length !== 10) {

                alert("Phone number must contain exactly 10 digits.");

                phone.focus();

                event.preventDefault();

                return;

            }

        }

        if (description && description.value.trim().length < 10) {

            alert("Please provide a proper problem description.");

            description.focus();

            event.preventDefault();

            return;

        }

    });

}


/*
=========================================
Multiple File Upload
=========================================
*/

function initializeFileUpload() {

    const input = document.getElementById("documents");

    const preview = document.getElementById("filePreview");

    if (!input || !preview) return;

    input.addEventListener("change", function () {

        preview.innerHTML = "";

        if (this.files.length === 0) return;

        Array.from(this.files).forEach(file => {

            const size = file.size / 1024 / 1024;

            if (size > 10) {

                alert(file.name + " exceeds 10 MB.");

                input.value = "";

                preview.innerHTML = "";

                return;

            }

            const extension = file.name.split(".").pop().toLowerCase();

            const allowed = [

                "pdf",

                "jpg",

                "jpeg",

                "png",

                "doc",

                "docx"

            ];

            if (!allowed.includes(extension)) {

                alert(file.name + " is not supported.");

                input.value = "";

                preview.innerHTML = "";

                return;

            }

            const item = document.createElement("div");

            item.innerHTML =

                `<i class="fa-solid fa-file"></i> ${file.name}`;

            preview.appendChild(item);

        });

    });

}


/*
=========================================
Description Counter
=========================================
*/

function initializeCharacterCounter() {

    const textarea = document.getElementById("description");

    const counter = document.getElementById("charCounter");

    if (!textarea || !counter) return;

    textarea.addEventListener("input", function () {

        counter.textContent =

            textarea.value.length + " characters";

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

                '<i class="fa-solid fa-spinner fa-spin"></i> Submitting...';

        });

    });

}
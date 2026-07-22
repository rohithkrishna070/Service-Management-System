
document.addEventListener("DOMContentLoaded", () => {

    initializeFlashMessages();

    initializeConfirmActions();

    initializeLoadingButtons();

    initializePasswordToggle();

    initializeAutoResize();

    initializeActiveLinks();

    initializeSmoothScroll();

});

function initializeFlashMessages() {

    const flashes = document.querySelectorAll(".flash");

    flashes.forEach(flash => {

        setTimeout(() => {

            flash.style.opacity = "0";

            flash.style.transform = "translateY(-10px)";

            setTimeout(() => {

                flash.remove();

            },300);

        },4000);

    });

}

function initializeConfirmActions() {

    const buttons = document.querySelectorAll("[data-confirm]");

    buttons.forEach(button => {

        button.addEventListener("click",function(event){

            const message = this.dataset.confirm;

            if(!confirm(message)){

                event.preventDefault();

            }

        });

    });

}

function initializeLoadingButtons() {

    document.querySelectorAll("form").forEach(form=>{

        form.addEventListener("submit",()=>{

            const button=form.querySelector("button[type='submit']");

            if(!button) return;

            button.disabled=true;

            button.dataset.original=button.innerHTML;

            button.innerHTML=`
                <i class="fa-solid fa-spinner fa-spin"></i>
                Please Wait...
            `;

        });

    });

}

function initializePasswordToggle(){

    document.querySelectorAll(".toggle-password").forEach(button=>{

        button.addEventListener("click",()=>{

            const input=button.previousElementSibling;

            if(input.type==="password"){

                input.type="text";

                button.innerHTML='<i class="fa-solid fa-eye-slash"></i>';

            }

            else{

                input.type="password";

                button.innerHTML='<i class="fa-solid fa-eye"></i>';

            }

        });

    });

}

function initializeAutoResize(){

    document.querySelectorAll("textarea").forEach(area=>{

        area.addEventListener("input",()=>{

            area.style.height="auto";

            area.style.height=area.scrollHeight+"px";

        });

    });

}

function initializeActiveLinks(){

    const current=window.location.pathname;

    document.querySelectorAll("nav a").forEach(link=>{

        if(link.getAttribute("href")===current){

            link.classList.add("active");

        }

    });

}

function initializeSmoothScroll(){

    document.querySelectorAll('a[href^="#"]').forEach(anchor=>{

        anchor.addEventListener("click",function(e){

            e.preventDefault();

            const target=document.querySelector(this.getAttribute("href"));

            if(target){

                target.scrollIntoView({

                    behavior:"smooth"

                });

            }

        });

    });

}


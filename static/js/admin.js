document.addEventListener("DOMContentLoaded", () => {

    animateCounters();

    initializeDashboardCards();

    initializeSearchFocus();

    initializeTableEffects();

    initializeCopyButtons();

});

function initializeDashboardCards(){

    const cards=document.querySelectorAll(".stat-card");

    cards.forEach((card,index)=>{

        card.style.opacity="0";

        card.style.transform="translateY(25px)";

        setTimeout(()=>{

            card.style.transition=".4s ease";

            card.style.opacity="1";

            card.style.transform="translateY(0)";

        },index*120);

    });

}
function animateCounters(){

    const counters=document.querySelectorAll(".stat-number");

    counters.forEach(counter=>{

        const target=parseInt(counter.innerText);

        if(isNaN(target)) return;

        let current=0;

        const increment=Math.max(1,Math.ceil(target/50));

        const timer=setInterval(()=>{

            current+=increment;

            if(current>=target){

                current=target;

                clearInterval(timer);

            }

            counter.innerText=current;

        },20);

    });

}

function initializeSearchFocus(){

    const search=document.querySelector(".search-bar input");

    if(!search) return;

    search.addEventListener("focus",()=>{

        search.parentElement.classList.add("active");

    });

    search.addEventListener("blur",()=>{

        search.parentElement.classList.remove("active");

    });

}

function initializeTableEffects(){

    document.querySelectorAll("tbody tr").forEach(row=>{

        row.addEventListener("mouseenter",()=>{

            row.classList.add("row-hover");

        });

        row.addEventListener("mouseleave",()=>{

            row.classList.remove("row-hover");

        });

    });

}

function initializeCopyButtons(){

    document.querySelectorAll(".copy-btn").forEach(button=>{

        button.addEventListener("click",()=>{

            navigator.clipboard.writeText(button.dataset.copy);

            button.innerHTML='<i class="fa-solid fa-check"></i>';

            setTimeout(()=>{

                button.innerHTML='<i class="fa-solid fa-copy"></i>';

            },1500);

        });

    });

}

function autoRefreshDashboard(){

    if(window.location.pathname!="/admin_dashboard") return;

    setInterval(()=>{

        location.reload();

    },300000);

}

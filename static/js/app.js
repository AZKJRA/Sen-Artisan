function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let i = 0; i < cookies.length; i += 1) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === `${name}=`) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function revealOnScroll() {
    const elements = document.querySelectorAll(".reveal-up");
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add("revealed");
            }
        });
    }, { threshold: 0.18 });
    elements.forEach((element) => observer.observe(element));
}

function runCounters() {
    document.querySelectorAll(".counter").forEach((element) => {
        const target = parseInt(element.dataset.counter || "0", 10);
        let current = 0;
        const step = Math.max(1, Math.round(target / 35));
        const timer = setInterval(() => {
            current += step;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            element.textContent = current;
        }, 30);
    });
}

function initLoader() {
    const loader = document.getElementById("page-loader");
    window.addEventListener("load", () => {
        setTimeout(() => loader?.classList.add("is-hidden"), 500);
    });
}

function initMaps() {
    document.querySelectorAll(".map-card").forEach((mapElement, index) => {
        const lat = parseFloat(mapElement.dataset.lat);
        const lng = parseFloat(mapElement.dataset.lng);
        if (Number.isNaN(lat) || Number.isNaN(lng) || typeof L === "undefined") {
            mapElement.innerHTML = '<div class="d-flex h-100 align-items-center justify-content-center text-slate-light p-4">Carte disponible des qu\'une position est definie.</div>';
            return;
        }
        const mapId = mapElement.id || `map-${index}`;
        mapElement.id = mapId;
        const map = L.map(mapId, { scrollWheelZoom: false }).setView([lat, lng], 13);
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution: '&copy; OpenStreetMap'
        }).addTo(map);
        L.marker([lat, lng]).addTo(map).bindPopup(mapElement.dataset.title || "Position");
    });
}

function initQuotePreview() {
    const form = document.getElementById("quote-preview-form");
    const previewBox = document.getElementById("quote-preview-box");
    if (!form || !previewBox) return;

    const refreshPreview = () => {
        const category = form.querySelector('[name="category"]')?.value;
        const offering = form.querySelector('[name="offering"]')?.value;
        const mode = form.querySelector('[name="mode"]')?.value;
        if (!category) return;

        $.getJSON("/api/quote-preview/", { category, offering, mode }, (response) => {
            const quote = response.quote;
            previewBox.innerHTML = `
                <strong>Estimation instantanee: ${Math.round(quote.amount).toLocaleString("fr-FR")} FCFA</strong>
                <div class="bullet-grid mt-3">
                    <div><i class="bi bi-hammer"></i> Main d'oeuvre: ${Math.round(quote.labor_cost).toLocaleString("fr-FR")} FCFA</div>
                    <div><i class="bi bi-box-seam"></i> Materiaux: ${Math.round(quote.materials_cost).toLocaleString("fr-FR")} FCFA</div>
                    <div><i class="bi bi-geo"></i> Deplacement: ${Math.round(quote.distance_fee).toLocaleString("fr-FR")} FCFA</div>
                    <div><i class="bi bi-lightning-charge"></i> Urgence: ${Math.round(quote.urgency_fee).toLocaleString("fr-FR")} FCFA</div>
                </div>
            `;
        });
    };

    form.querySelectorAll("select,input").forEach((field) => field.addEventListener("change", refreshPreview));
    refreshPreview();
}

function renderChatMessages(messages) {
    const box = document.getElementById("chat-messages");
    const currentUser = parseInt(box.dataset.currentUser || "0", 10);
    box.innerHTML = messages.map((message) => `
        <div class="chat-bubble ${message.sender_id === currentUser ? "chat-self" : "chat-other"}">
            <strong>${message.sender}</strong>
            <p>${message.content}</p>
            <small>${message.created_at}</small>
        </div>
    `).join("");
    box.scrollTop = box.scrollHeight;
}

function initChat() {
    const box = document.getElementById("chat-messages");
    const form = document.getElementById("chat-form");
    if (!box || !form) return;
    const apiUrl = box.dataset.apiUrl;
    const sendUrl = form.dataset.sendUrl;
    const contentField = form.querySelector("textarea");

    const fetchMessages = () => {
        $.getJSON(apiUrl, (response) => renderChatMessages(response.messages));
    };

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        $.post({
            url: sendUrl,
            data: { content: contentField.value, csrfmiddlewaretoken: getCookie("csrftoken") },
            success: () => {
                contentField.value = "";
                fetchMessages();
            }
        });
    });

    fetchMessages();
    setInterval(fetchMessages, 5000);
}

function initTrackingPoller() {
    const timeline = document.getElementById("tracking-timeline");
    if (!timeline) return;
    const trackingUrl = timeline.dataset.trackingUrl;
    const refresh = () => {
        $.getJSON(trackingUrl, (response) => {
            timeline.innerHTML = response.tracking.map((item) => `
                <div class="timeline-item">
                    <div class="timeline-dot"></div>
                    <div>
                        <strong>${item.stage}</strong>
                        <p class="mb-1">${item.note || ""}</p>
                        <small>${item.created_at}</small>
                    </div>
                </div>
            `).join("");
        });
    };
    refresh();
    setInterval(refresh, 7000);
}

function initNotifications() {
    if (document.body.dataset.auth !== "1") return;
    let previousUnread = null;
    const refresh = () => {
        $.getJSON("/api/notifications/", (response) => {
            if (previousUnread !== null && response.unread > previousUnread && "Notification" in window && Notification.permission === "granted") {
                const latest = response.notifications[0];
                if (latest) {
                    new Notification(latest.title, { body: latest.body });
                }
            }
            previousUnread = response.unread;
        });
    };
    if ("Notification" in window && Notification.permission === "default") {
        Notification.requestPermission();
    }
    refresh();
    setInterval(refresh, 20000);
}

function initRoleFields() {
    const form = document.getElementById("register-form");
    if (!form) return;
    const roleField = form.querySelector('[name="role"]');
    const artisanFields = form.querySelectorAll(".role-artisan-field");
    const sync = () => {
        const isArtisan = roleField.value === "artisan";
        artisanFields.forEach((field) => {
            field.style.display = isArtisan ? "" : "none";
        });
    };
    roleField?.addEventListener("change", sync);
    sync();
}

document.addEventListener("DOMContentLoaded", () => {
    initLoader();
    revealOnScroll();
    runCounters();
    initMaps();
    initQuotePreview();
    initChat();
    initTrackingPoller();
    initNotifications();
    initRoleFields();
});

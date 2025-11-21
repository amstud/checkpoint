// ================================
// WEEK SELECTOR — MINI CALENDAR
// ================================

// Lundi de la semaine actuelle (stocké quand l'utilisateur clique)
let currentWeekMonday = null;

// Formatage des jours
function updateWeekHeaders(mondayDate) {
    const headers = document.querySelectorAll(".day-header");
    if (!headers.length) return;

    for (let i = 0; i < headers.length; i++) {
        const d = new Date(mondayDate);
        d.setDate(d.getDate() + i);

        const weekday = d.toLocaleDateString("en-US", { weekday: "short" });
        const dayMonth = d.toLocaleDateString("en-US", {day: "numeric" });

        headers[i].textContent = `${weekday} ${dayMonth}`;
    }
}

function getMonday(d) {
    const date = new Date(d);
    const day = (date.getDay() + 6) % 7;
    date.setDate(date.getDate() - day);
    return date;
}

// ================================
// INITIALISATION DOM — UN SEUL LISTENER
// ================================
window.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // MINI CALENDAR LOGIC
    // ==========================================
    const cal = document.querySelector(".mini-calendar");
    if (cal) {
        const monthLabel = cal.querySelector(".cal-month");
        const grid = cal.querySelector(".cal-grid");
        const prevBtn = cal.querySelector(".prev-month");
        const nextBtn = cal.querySelector(".next-month");

        let current = new Date();

        const monthFormatter = new Intl.DateTimeFormat("en-US", {
            month: "long",
            year: "numeric",
        });

        function buildMonth(dateToShow) {
            grid.querySelectorAll(".day").forEach(n => n.remove());

            const y = dateToShow.getFullYear();
            const m = dateToShow.getMonth();

            monthLabel.textContent = monthFormatter.format(dateToShow);

            const first = new Date(y, m, 1);
            const last = new Date(y, m + 1, 0);

            let offset = (first.getDay() + 6) % 7;

            for (let i = 0; i < offset; i++) {
                const empty = document.createElement("div");
                empty.classList.add("day", "empty");
                grid.appendChild(empty);
            }

            for (let d = 1; d <= last.getDate(); d++) {
                const date = new Date(y, m, d);
                const div = document.createElement("div");

                div.classList.add("day");
                div.textContent = d;

                // 🔥 données nécessaires
                div.dataset.day = d;
                div.dataset.month = m;
                div.dataset.year = y;
                div.dataset.date = date.toISOString(); // 🔥 obligatoire


                div.addEventListener("click", () => {
                    selectWeek(date);
                    highlightWeek(date);   // 🔥 appelle ton highlight ici
                });

                grid.appendChild(div);
            }

        }





        function clearSelection() {
            grid.querySelectorAll(".day.selected").forEach(d =>
                d.classList.remove("selected")
            );
        }

        function selectWeek(date) {
            clearSelection();

            const monday = getMonday(date);

            currentWeekMonday = monday.toISOString();
            updateWeekHeaders(monday);

            highlightWeek(date); //
            grid.querySelectorAll(".day").forEach(cell => {
                if (!cell.dataset.date) return;

                const cellDate = new Date(cell.dataset.date);
                const diff = (cellDate - monday) / (1000 * 3600 * 24);

                if (diff >= 0 && diff < 7) cell.classList.add("selected");
            });

            document.dispatchEvent(new CustomEvent("weekChange", {
                detail: { monday: monday.toISOString() }
            }));
        }

        prevBtn.addEventListener("click", () => {
            current.setMonth(current.getMonth() - 1);
            buildMonth(current);
        });

        nextBtn.addEventListener("click", () => {
            current.setMonth(current.getMonth() + 1);
            buildMonth(current);
        });

        buildMonth(current);
        selectWeek(new Date())

        // =========================
        // HOVER : highlight toute la semaine
        // =========================
        grid.addEventListener("mouseover", (e) => {
            const cell = e.target.closest(".day");
            if (!cell || !cell.dataset.date) return;

            highlightHoverWeek(new Date(cell.dataset.date));
        });

        grid.addEventListener("mouseout", () => {
            document.querySelectorAll(".day.week-hover").forEach(d =>
                d.classList.remove("week-hover")
            );
        });
    }

    // ==========================================
    // PLANNING — EDIT MODE, POPUPS, SAVE, LOAD
    // ==========================================
    const cells = document.querySelectorAll(".calendar-cell");
    const editButton = document.querySelector(".add-button");
    let editMode = false;

    const isUnavailable = txt => ["indisponible", "unavailable"].includes(txt.trim().toLowerCase());
    const isAvailable = txt => ["disponible", "available"].includes(txt.trim().toLowerCase());

    cells.forEach(cell => {
        const t = cell.textContent.trim();
        cell.classList.remove("available", "unavailable");

        if (isUnavailable(t)) cell.classList.add("unavailable");
        else if (isAvailable(t) || t.length) cell.classList.add("available");
    });

    function setButtonInactive() {
        editButton.classList.remove("active");
        editButton.innerHTML = `<i class="fa-solid fa-plus"></i> Add Slot`;
    }
    function setButtonActive() {
        editButton.classList.add("active");
        editButton.textContent = "Finish editing";
    }
    setButtonInactive();

    editButton.addEventListener("click", () => {
        editMode = !editMode;
        if (editMode) setButtonActive();
        else {
            setButtonInactive();
            document.querySelectorAll(".edit-popup").forEach(p => p.remove());
        }
    });

    function openEditPopup(cell) {
        document.querySelectorAll(".edit-popup").forEach(p => p.remove());

        const popup = document.createElement("div");
        popup.classList.add("edit-popup");
        popup.innerHTML = `
        <input class="edit-input" value="${cell.textContent.trim()}">

        <div class="quick-options">
            <button class="quick-btn available-btn">Available</button>
            <button class="quick-btn unavailable-btn">Unavailable</button>
        </div>

        <div class="popup-actions">
            <button class="save-btn">✔</button>
            <button class="delete-btn">✖</button>
        </div>

        <div class="error-msg" style="display:none; color:#ff5555; margin-top:6px; font-size:13px;">
            Invalid text (letters, numbers, accents only, max 30 chars)
        </div>
    `;
        document.body.appendChild(popup);

        const r = cell.getBoundingClientRect();
        popup.style.left = `${r.left + window.scrollX}px`;
        popup.style.top = `${r.top + window.scrollY - 160}px`;

        const input = popup.querySelector(".edit-input");
        const errorBox = popup.querySelector(".error-msg");

        const validFreeInput = /^[a-zA-Z0-9À-ÿ\s\-']{1,30}$/;

        function apply(val) {
            const raw = val.trim().toLowerCase();

            // ---------------------------------------
            // 1) CHAMP VIDE → erreur + popup reste ouvert
            // ---------------------------------------
            if (raw === "") {
                showError("This field cannot be empty.");
                return;
            }

            // ---------------------------------------
            // 2) REGEX → texte libre invalide
            // ---------------------------------------
            if (
                !isAvailable(raw) &&
                !isUnavailable(raw) &&
                !validFreeInput.test(raw)
            ) {
                showError("Invalid text (letters, numbers, accents only, max 30 chars)");
                return;
            }

            // ---------------------------------------
            // 3) Tout est OK → on applique
            // ---------------------------------------
            clearError();
            cell.classList.remove("available", "unavailable");

            if (isUnavailable(raw)) {
                cell.textContent = "Unavailable";
                cell.classList.add("unavailable");
            } else if (isAvailable(raw)) {
                cell.textContent = "Available";
                cell.classList.add("available");
            } else {
                cell.textContent = val.trim();
                cell.classList.add("available");
            }

            popup.remove();
            saveSchedule();
        }

        // ---------------------------------------
        // Fonction pour afficher l'erreur + animation
        // ---------------------------------------
        function showError(msg) {
            errorBox.style.display = "block";
            errorBox.textContent = msg;

            input.classList.add("input-error");

            // relance l’animation
            input.style.animation = "none";
            void input.offsetWidth;
            input.style.animation = "shake 0.25s ease";
        }

        function clearError() {
            errorBox.style.display = "none";
            input.classList.remove("input-error");
        }

        // BOUTONS
        popup.querySelector(".save-btn").onclick = () => apply(input.value);
        popup.querySelector(".delete-btn").onclick = () => {
            cell.textContent = "";
            cell.classList.remove("available", "unavailable");
            popup.remove();
            saveSchedule();
        };

        popup.querySelector(".available-btn").onclick = () => apply("Available");
        popup.querySelector(".unavailable-btn").onclick = () => apply("Unavailable");
    }


    cells.forEach(cell => {
        cell.addEventListener("click", e => {
            if (!editMode) return;
            e.stopPropagation();
            openEditPopup(cell);
        });
    });

    function saveSchedule() {
        const data = [];
        document.querySelectorAll(".calendar-cell").forEach((cell, index) => {
            data.push({
                id: index,
                content: cell.textContent.trim(),
                state: cell.classList.contains("unavailable") ? "unavailable" : "available",
                week: currentWeekMonday
            });
        });

        fetch("/api/planning", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ items: data })
        });
    }

    function loadSchedule() {
        fetch("/api/planning")
            .then(r => r.json())
            .then(payload => {
                const items = payload.items || [];
                const cells = document.querySelectorAll(".calendar-cell");

                items.forEach((it, i) => {
                    if (!cells[i]) return;
                    const cell = cells[i];

                    cell.textContent = it.content || "";
                    cell.classList.remove("available", "unavailable");

                    if (it.state === "unavailable") cell.classList.add("unavailable");
                    else if (cell.textContent.length) cell.classList.add("available");
                });
            });
    }

    loadSchedule();
});
function highlightWeek(selectedDate) {
    const days = document.querySelectorAll('.mini-calendar .day');

    days.forEach(d => d.classList.remove('week-highlight', 'week-selected'));

    if (!selectedDate) return;

    const sel = new Date(selectedDate);
    const weekday = sel.getDay(); // 0=Sun, 1=Mon...

    // On se base sur Lundi comme début
    const monday = new Date(sel);
    monday.setDate(sel.getDate() - ((weekday + 6) % 7));

    for (let i = 0; i < 7; i++) {
        const day = new Date(monday);
        day.setDate(monday.getDate() + i);

        const match = [...days].find(d =>
            Number(d.textContent) === day.getDate() &&
            d.dataset.month == day.getMonth() &&
            d.dataset.year == day.getFullYear()
        );

        if (match) {
            match.classList.add("week-highlight");

            // jour sélectionné = plus visible
            if (day.toDateString() === sel.toDateString()) {
                match.classList.add("week-selected");
            }
        }
    }
}

function highlightHoverWeek(date) {
    document.querySelectorAll(".day.week-hover").forEach(d =>
        d.classList.remove("week-hover")
    );

    const monday = getMonday(date);

    const days = document.querySelectorAll(".mini-calendar .day");
    for (let i = 0; i < 7; i++) {
        const d = new Date(monday);
        d.setDate(monday.getDate() + i);

        const match = [...days].find(x =>
            Number(x.textContent) === d.getDate() &&
            x.dataset.month == d.getMonth() &&
            x.dataset.year == d.getFullYear()
        );

        if (match) match.classList.add("week-hover");
    }
}



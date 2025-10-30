// ================================
// Schedule – UI & Edit Logic
// ================================
window.addEventListener("DOMContentLoaded", () => {
  const cells = document.querySelectorAll(".calendar-cell");
  const editButton = document.querySelector(".add-button");
  let editMode = false;

  // --- Helpers ---
  const isUnavailable = (txt) => {
    const t = txt.trim().toLowerCase();
    return t === "indisponible" || t === "unavailable";
  };
  const isAvailable = (txt) => {
    const t = txt.trim().toLowerCase();
    return t === "disponible" || t === "available";
  };

  // --- Initial coloring based on text (FR/EN) ---
  cells.forEach((cell) => {
    const text = cell.textContent.trim();
    cell.classList.remove("available", "unavailable");
    if (isUnavailable(text)) cell.classList.add("unavailable");
    else if (isAvailable(text) || text.length) cell.classList.add("available");
  });

  // --- Edit button toggle ---
  const setButtonInactive = () => {
    editButton.classList.remove("active");
    editButton.innerHTML = `<i class="fa-solid fa-plus"></i> Add Slot`;
  };
  const setButtonActive = () => {
    editButton.classList.add("active");
    editButton.textContent = "Finish editing";
  };
  setButtonInactive();

  editButton.addEventListener("click", () => {
    editMode = !editMode;
    if (editMode) {
      setButtonActive();
    } else {
      setButtonInactive();
      document.querySelectorAll(".edit-popup").forEach((p) => p.remove());
    }
  });

  // --- Open popup near a cell ---
  function openEditPopup(cell) {
    // Remove others
    document.querySelectorAll(".edit-popup").forEach((p) => p.remove());

    const popup = document.createElement("div");
    popup.classList.add("edit-popup");
    popup.innerHTML = `
      <input type="text" class="edit-input" placeholder="Edit content..." value="${cell.textContent.trim()}" />
      <div class="quick-options">
        <button class="quick-btn available-btn">Available</button>
        <button class="quick-btn unavailable-btn">Unavailable</button>
      </div>
      <div class="popup-actions">
        <button class="save-btn" title="Save">✔</button>
        <button class="delete-btn" title="Delete this slot">✖</button>
      </div>
    `;
    document.body.appendChild(popup);
    popup.classList.add("show");

    // Position
    const rect = cell.getBoundingClientRect();
    const popupRect = { w: 230, h: 150 };
    let left = rect.left + window.scrollX + rect.width / 2 - popupRect.w / 2;
    let top = rect.top + window.scrollY - popupRect.h - 10;
    if (top < window.scrollY) top = rect.bottom + window.scrollY + 10;
    popup.style.left = `${left}px`;
    popup.style.top = `${top}px`;

    // Elements
    const input = popup.querySelector(".edit-input");
    const saveBtn = popup.querySelector(".save-btn");
    const deleteBtn = popup.querySelector(".delete-btn");
    const availableBtn = popup.querySelector(".available-btn");
    const unavailableBtn = popup.querySelector(".unavailable-btn");

    input.focus();

    // Apply helper
    function applyValue(value) {
      const raw = value.trim();
      const low = raw.toLowerCase();

      cell.classList.remove("available", "unavailable");

      if (low === "indisponible" || low === "unavailable") {
        cell.textContent = "Unavailable";
        cell.classList.add("unavailable");
      } else if (low === "disponible" || low === "available" || low === "") {
        cell.textContent = raw === "" ? "Available" : "Available";
        cell.classList.add("available");
      } else {
        cell.textContent = raw;
        cell.classList.add("available");
      }
      popup.remove();
      saveSchedule();
    }

    // Save (✔)
    saveBtn.addEventListener("click", () => {
      const val = input.value;
      if (val.trim() === "") {
        // small feedback
        input.style.borderColor = "#ff4444";
        input.style.boxShadow = "0 0 8px #ff444480";
        setTimeout(() => {
          input.style.borderColor = "#ffcc00";
          input.style.boxShadow = "0 0 6px #ffcc00a0";
        }, 700);
        return;
      }
      applyValue(val);
    });

    // Delete (✖) – clear cell and save
    deleteBtn.addEventListener("click", () => {
      cell.textContent = "";
      cell.classList.remove("available", "unavailable");
      popup.remove();
      saveSchedule();
    });

    // Quick actions
    availableBtn.addEventListener("click", () => applyValue("Available"));
    unavailableBtn.addEventListener("click", () => applyValue("Unavailable"));

    // Close on outside click
    const outsideHandler = (e) => {
      if (!popup.contains(e.target) && e.target !== cell) {
        popup.remove();
        document.removeEventListener("click", outsideHandler);
      }
    };
    setTimeout(() => document.addEventListener("click", outsideHandler), 0);
  }

  // Click on cell → open popup in edit mode
  cells.forEach((cell) => {
    cell.addEventListener("click", (e) => {
      if (!editMode) return;
      e.stopPropagation();
      openEditPopup(cell);
    });
  });

  // --- Save to backend (Flask) ---
  function saveSchedule() {
    const data = [];
    document.querySelectorAll(".calendar-cell").forEach((cell, index) => {
      const txt = cell.textContent.trim();
      data.push({
        id: index,
        content: txt,
        state: cell.classList.contains("unavailable") ? "unavailable" : "available",
      });
    });

    fetch("/api/planning", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: data }),
    })
      .then((res) => {
        if (!res.ok) throw new Error("Server returned " + res.status);
        return res.json().catch(() => ({}));
      })
      .then(() => console.log("✅ Schedule saved"))
      .catch(() => console.log("ℹ️ Save skipped (endpoint missing)."));
  }

  // --- Load from backend (Flask) ---
  function loadSchedule() {
    fetch("/api/planning")
      .then((res) => {
        if (!res.ok) throw new Error("No data");
        return res.json();
      })
      .then((payload) => {
        const items = payload.items || [];
        const cells = document.querySelectorAll(".calendar-cell");
        items.forEach((it, i) => {
          const cell = cells[i];
          if (!cell) return;
          cell.textContent = it.content || "";
          cell.classList.remove("available", "unavailable");
          if ((it.state || "").toLowerCase() === "unavailable") {
            cell.classList.add("unavailable");
          } else if (cell.textContent.length) {
            cell.classList.add("available");
          }
        });
      })
      .catch(() => {
        // silent if endpoint missing
      });
  }

  loadSchedule();
});

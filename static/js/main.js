// CampusFind – Lightweight client-side enhancements

document.addEventListener("DOMContentLoaded", function () {
  // Mobile sidebar drawer toggle
  const menuBtn = document.getElementById("menuToggle");
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebarOverlay");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("open");
    if (overlay) overlay.classList.remove("open");
  }

  if (menuBtn && sidebar && overlay) {
    menuBtn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("open");
    });
    overlay.addEventListener("click", closeSidebar);
  }

  // Dismissible alert banners
  document.querySelectorAll(".alert-close").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const parent = btn.closest(".alert");
      if (parent) parent.remove();
    });
  });

  // Confirmation prompt for destructive actions
  document.querySelectorAll("[data-confirm]").forEach(function (el) {
    const handler = function (event) {
      const message = el.getAttribute("data-confirm");
      if (message && !window.confirm(message)) {
        event.preventDefault();
      }
    };
    if (el.tagName === "FORM") {
      el.addEventListener("submit", handler);
    } else {
      el.addEventListener("click", handler);
    }
  });
});

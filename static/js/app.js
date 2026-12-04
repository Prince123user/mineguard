// Small interface behaviours shared by every page.
(function () {
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // Mobile sidebar.
  const sidebar = document.getElementById("sidebar");
  const toggle = document.querySelector("[data-sidebar-toggle]");
  const setOpen = (open) => {
    if (!sidebar) return;
    sidebar.classList.toggle("open", open);
    document.body.classList.toggle("sidebar-open", open);
    if (toggle) toggle.setAttribute("aria-expanded", String(open));
  };
  if (toggle) toggle.addEventListener("click", () => setOpen(!sidebar.classList.contains("open")));
  $$("[data-sidebar-close]").forEach((el) => el.addEventListener("click", () => setOpen(false)));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") setOpen(false); });

  // Flash messages: dismiss on click; success messages fade after a while.
  const hide = (el) => { el.classList.add("fade-out"); setTimeout(() => { el.hidden = true; }, 400); };
  $$("[data-dismiss-flash]").forEach((b) => b.addEventListener("click", () => hide(b.closest(".flash"))));
  $$(".flash[data-autohide]").forEach((f) => setTimeout(() => hide(f), 7000));

  // Ask before destructive actions: <form data-confirm="...">.
  $$("form[data-confirm]").forEach((form) => form.addEventListener("submit", (e) => {
    if (!window.confirm(form.dataset.confirm)) { e.preventDefault(); e.stopImmediatePropagation(); }
  }));

  // Busy state for slow actions: <button data-busy="Validating…">. Prevents double submits.
  $$("form").forEach((form) => form.addEventListener("submit", (e) => {
    if (e.defaultPrevented) return;
    const btn = e.submitter && e.submitter.dataset.busy !== undefined ? e.submitter : null;
    if (!btn) return;
    if (btn.name) {  // keep the clicked button's name/value in the submitted data
      const h = document.createElement("input");
      h.type = "hidden"; h.name = btn.name; h.value = btn.value; form.appendChild(h);
    }
    setTimeout(() => {
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>${btn.dataset.busy || "Working…"}`;
    }, 0);
  }));

  // Filter a table as you type: <input data-filter-table="#id">.
  $$("[data-filter-table]").forEach((input) => {
    const table = document.querySelector(input.dataset.filterTable);
    if (!table) return;
    const rows = $$("tbody tr", table).filter((r) => !r.hasAttribute("data-filter-empty"));
    const empty = table.querySelector("[data-filter-empty]");
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      let shown = 0;
      rows.forEach((r) => {
        const hit = !q || r.textContent.toLowerCase().includes(q);
        r.hidden = !hit;
        if (hit) shown++;
      });
      if (empty) empty.hidden = shown !== 0;
    });
  });

  // Show / hide password.
  $$("[data-toggle-password]").forEach((b) => b.addEventListener("click", () => {
    const input = document.getElementById(b.dataset.togglePassword);
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    b.textContent = show ? "Hide" : "Show";
    b.setAttribute("aria-pressed", String(show));
  }));

  // Whole-row links: <tr data-href="...">, keeping real links and buttons working.
  $$("tr[data-href]").forEach((tr) => tr.addEventListener("click", (e) => {
    if (e.target.closest("a, button, input, select, label")) return;
    window.location.href = tr.dataset.href;
  }));
})();

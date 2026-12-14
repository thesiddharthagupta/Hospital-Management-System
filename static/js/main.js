/* Hospital Management System - interactive behaviour */
document.addEventListener("DOMContentLoaded", function () {

  // ---- Sidebar toggle (mobile / tablet) ----
  var sidebar = document.getElementById("sidebar");
  var backdrop = document.getElementById("sidebarBackdrop");
  var toggle = document.getElementById("sidebarToggle");
  function setSidebar(open) {
    if (!sidebar) return;
    sidebar.classList.toggle("open", open);
    backdrop.classList.toggle("show", open);
  }
  if (toggle) toggle.addEventListener("click", function () { setSidebar(!sidebar.classList.contains("open")); });
  if (backdrop) backdrop.addEventListener("click", function () { setSidebar(false); });

  // ---- Auto-dismiss flash messages ----
  document.querySelectorAll(".alert-auto").forEach(function (el) {
    setTimeout(function () {
      var inst = bootstrap.Alert.getOrCreateInstance(el);
      inst.close();
    }, 5000);
  });

  // ---- Delete confirmation modal ----
  var delModal = document.getElementById("deleteModal");
  if (delModal) {
    delModal.addEventListener("show.bs.modal", function (e) {
      var btn = e.relatedTarget;
      document.getElementById("deleteForm").action = btn.getAttribute("data-url");
      document.getElementById("deleteName").textContent = btn.getAttribute("data-name");
      document.getElementById("deleteWarn").textContent = btn.getAttribute("data-warn") || "";
    });
  }

  // ---- Generic confirm for action buttons ----
  document.querySelectorAll("form[data-confirm]").forEach(function (f) {
    f.addEventListener("submit", function (e) {
      if (!confirm(f.getAttribute("data-confirm"))) e.preventDefault();
    });
  });

  // ---- Bill form: live total + appointment helper ----
  var billForm = document.getElementById("billForm");
  if (billForm) {
    var fields = ["consultation_fee", "medicine_charges", "room_charges", "other_charges"];
    var totalEl = document.getElementById("liveTotal");
    function recalc() {
      var sum = 0;
      fields.forEach(function (n) { sum += parseFloat(billForm.elements[n].value) || 0; });
      totalEl.textContent = sum.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    fields.forEach(function (n) { billForm.elements[n].addEventListener("input", recalc); });
    recalc();

    var patientSel = billForm.elements["patient_id"];
    var apptSel = billForm.elements["appointment_id"];
    function filterAppointments() {
      var pid = patientSel.value;
      Array.prototype.forEach.call(apptSel.options, function (o) {
        if (!o.value) return;
        var show = !pid || o.getAttribute("data-patient") === pid;
        o.hidden = !show;
        o.disabled = !show;
      });
      var cur = apptSel.options[apptSel.selectedIndex];
      if (cur && cur.value && cur.disabled) apptSel.value = "";
    }
    patientSel.addEventListener("change", filterAppointments);
    apptSel.addEventListener("change", function () {
      var o = apptSel.options[apptSel.selectedIndex];
      if (o && o.value) {
        patientSel.value = o.getAttribute("data-patient");
        filterAppointments();
        billForm.elements["consultation_fee"].value = o.getAttribute("data-fee");
        recalc();
      }
    });
    filterAppointments();

    var statusSel = billForm.elements["payment_status"];
    var methodBox = document.getElementById("methodBox");
    function toggleMethod() { methodBox.style.display = statusSel.value === "Paid" ? "" : "none"; }
    statusSel.addEventListener("change", toggleMethod);
    toggleMethod();
  }

  // ---- Phone fields: digits only ----
  document.querySelectorAll("input[data-digits]").forEach(function (inp) {
    inp.addEventListener("input", function () { inp.value = inp.value.replace(/\D/g, "").slice(0, 10); });
  });

  // ---- Print button ----
  document.querySelectorAll("[data-print]").forEach(function (b) {
    b.addEventListener("click", function () { window.print(); });
  });

  // ---- Dark / Light theme toggle ----
  var themeBtn = document.getElementById("themeToggle");
  var themeIcon = document.getElementById("themeIcon");
  function syncThemeIcon() {
    if (!themeIcon) return;
    var isDark = document.documentElement.getAttribute("data-theme") === "dark";
    themeIcon.className = isDark ? "bi bi-sun-fill" : "bi bi-moon-stars";
  }
  syncThemeIcon();
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (isDark) {
        document.documentElement.removeAttribute("data-theme");
        localStorage.setItem("hms-theme", "light");
      } else {
        document.documentElement.setAttribute("data-theme", "dark");
        localStorage.setItem("hms-theme", "dark");
      }
      syncThemeIcon();
    });
  }

  // ---- Dashboard Weekly / Monthly chart toggle ----
  var overviewBtns = document.querySelectorAll("[data-overview-mode]");
  var weeklyPane = document.getElementById("overviewWeekly");
  var monthlyPane = document.getElementById("overviewMonthly");
  if (overviewBtns.length && weeklyPane && monthlyPane) {
    overviewBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var mode = btn.getAttribute("data-overview-mode");
        overviewBtns.forEach(function (b) { b.classList.toggle("active", b === btn); });
        weeklyPane.classList.toggle("d-none", mode !== "weekly");
        monthlyPane.classList.toggle("d-none", mode !== "monthly");
      });
    });
  }
});

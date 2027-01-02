// Small UX helpers only; all shopping logic works without JavaScript too.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!window.confirm(form.getAttribute("data-confirm"))) e.preventDefault();
    });
  });
});

// Fade/slide cards in as they scroll into view (progressive enhancement).
document.addEventListener("DOMContentLoaded", function () {
  var els = document.querySelectorAll(".card, .catcard, .offer");
  if (!("IntersectionObserver" in window)) return;
  els.forEach(function (el) { el.classList.add("reveal"); });
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("in");
        io.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08 });
  els.forEach(function (el) { io.observe(el); });
});

// Mobile menu toggle
document.addEventListener("DOMContentLoaded", function () {
  var btn = document.getElementById("menubtn");
  var nav = document.getElementById("navlinks");
  if (btn && nav) {
    btn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      btn.textContent = open ? "✕" : "☰";
    });
  }
  // Back to top
  var top = document.getElementById("backtotop");
  if (top) {
    window.addEventListener("scroll", function () {
      top.classList.toggle("show", window.scrollY > 500);
    }, { passive: true });
    top.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
});

// Inline client-side validation (server re-validates everything too).
// Wrong input -> red border + clear error under the field, form does not submit.
document.addEventListener("DOMContentLoaded", function () {
  function fieldError(input, message) {
    input.classList.add("invalid");
    var wrap = input.closest(".field") || input.parentElement;
    var err = wrap.querySelector(".client-error");
    if (!err) {
      err = document.createElement("span");
      err.className = "error client-error";
      wrap.appendChild(err);
    }
    err.textContent = message;
  }
  function clearError(input) {
    input.classList.remove("invalid");
    var wrap = input.closest(".field") || input.parentElement;
    var err = wrap.querySelector(".client-error");
    if (err) err.remove();
  }
  function validate(input) {
    var value = (input.value || "").trim();
    var label = input.getAttribute("aria-label") || input.name || "This field";
    if (input.hasAttribute("required") && !value) {
      fieldError(input, "This field is required.");
      return false;
    }
    if (!value) { clearError(input); return true; }
    if (input.type === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      fieldError(input, "Enter a valid email address, e.g. you@example.com.");
      return false;
    }
    if (input.type === "tel") {
      var digits = value.replace(/[\s\-()]/g, "");
      if (!/^(\+92|0)3\d{9}$/.test(digits)) {
        fieldError(input, "Enter a valid Pakistani mobile number, e.g. 0300-1234567.");
        return false;
      }
    }
    var min = parseInt(input.getAttribute("minlength") || "0", 10);
    if (min && value.length < min) {
      fieldError(input, "Please enter at least " + min + " characters.");
      return false;
    }
    var pattern = input.getAttribute("pattern");
    if (pattern && input.type !== "tel") {
      try {
        if (!new RegExp("^(?:" + pattern + ")$").test(value)) {
          fieldError(input, "Please check this field — the format is not correct.");
          return false;
        }
      } catch (e) { /* ignore bad pattern */ }
    }
    clearError(input);
    return true;
  }
  document.querySelectorAll("form[data-validate]").forEach(function (form) {
    var inputs = form.querySelectorAll("input, textarea, select");
    inputs.forEach(function (input) {
      input.addEventListener("blur", function () {
        // Do not flag untouched empty fields on blur (avoids layout shift
        // moving the element the user is about to click).
        if ((input.value || "").trim() || input.classList.contains("invalid")) validate(input);
      });
      input.addEventListener("input", function () {
        if (input.classList.contains("invalid")) validate(input);
      });
    });
    form.addEventListener("submit", function (e) {
      var firstBad = null;
      inputs.forEach(function (input) {
        if (input.type === "hidden" || input.type === "radio" || input.type === "checkbox") return;
        if (!validate(input) && !firstBad) firstBad = input;
      });
      // Password confirmation check (signup)
      var p1 = form.querySelector("[name=password1]");
      var p2 = form.querySelector("[name=password2]");
      if (p1 && p2 && p1.value && p2.value && p1.value !== p2.value) {
        fieldError(p2, "Passwords do not match. Please type the same password again.");
        if (!firstBad) firstBad = p2;
      }
      if (firstBad) {
        e.preventDefault();
        firstBad.focus();
        firstBad.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  });
});

// Premium touches: sticky header shadow, sale countdown, button ripple
document.addEventListener("DOMContentLoaded", function () {
  var header = document.querySelector("header.site");
  if (header) {
    var onScroll = function () { header.classList.toggle("scrolled", window.scrollY > 8); };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }
  var cdBox = document.querySelector(".countdown[data-sale-ends]");
  var dEl = document.getElementById("cd-d"), h = document.getElementById("cd-h"),
      m = document.getElementById("cd-m"), sEl = document.getElementById("cd-s");
  if (h && m && sEl) {
    // Rolling deadline: end of current month; if passed/invalid, next month.
    // Never settles on 00:00:00.
    var endOfMonth = function (base) {
      var end = new Date(base.getFullYear(), base.getMonth() + 1, 0, 23, 59, 59);
      if (end <= base) end = new Date(base.getFullYear(), base.getMonth() + 2, 0, 23, 59, 59);
      return end;
    };
    var end = cdBox ? new Date(cdBox.getAttribute("data-sale-ends")) : null;
    if (!end || isNaN(end) || end <= new Date()) end = endOfMonth(new Date());
    var pad = function (n) { return String(n).padStart(2, "0"); };
    var tick = function () {
      var now = new Date();
      if (end <= now) end = endOfMonth(now); // roll over instead of sticking at zero
      var diff = Math.max(1, Math.floor((end - now) / 1000));
      if (dEl) dEl.textContent = pad(Math.floor(diff / 86400));
      h.textContent = pad(Math.floor(diff % 86400 / 3600));
      m.textContent = pad(Math.floor(diff % 3600 / 60));
      sEl.textContent = pad(diff % 60);
    };
    tick();
    setInterval(tick, 1000);
  }
  document.querySelectorAll(".btn, .search button").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      var rect = btn.getBoundingClientRect();
      var size = Math.max(rect.width, rect.height);
      var ripple = document.createElement("span");
      ripple.className = "ripple";
      ripple.style.width = ripple.style.height = size + "px";
      ripple.style.left = (e.clientX - rect.left - size / 2) + "px";
      ripple.style.top = (e.clientY - rect.top - size / 2) + "px";
      btn.appendChild(ripple);
      setTimeout(function () { ripple.remove(); }, 600);
    });
  });
});

// Progressive enhancement only: the page is fully usable without JavaScript.
(function () {
  var root = document.documentElement;
  root.classList.add("js");

  // Mobile menu toggle
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    var setOpen = function (open) {
      nav.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    };
    toggle.addEventListener("click", function () {
      setOpen(!nav.classList.contains("open"));
    });
    nav.addEventListener("click", function (e) {
      if (e.target.tagName === "A") setOpen(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  // Highlight the link for the section in view (site menu and programme days)
  var highlight = function (list) {
    if (!list || !("IntersectionObserver" in window)) return;
    var links = {};
    list.querySelectorAll('a[href^="#"]').forEach(function (a) {
      links[a.getAttribute("href").slice(1)] = a;
    });
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        Object.keys(links).forEach(function (id) { links[id].removeAttribute("aria-current"); });
        var a = links[entry.target.id];
        if (a) a.setAttribute("aria-current", "true");
      });
    }, { rootMargin: "-45% 0px -50% 0px" });
    Object.keys(links).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) observer.observe(el);
    });
  };
  highlight(nav);
  highlight(document.querySelector(".pg-nav"));

  // Keep the programme's day switcher directly below the site header
  var header = document.querySelector(".site-header");
  if (header) {
    var setHeight = function () { root.style.setProperty("--header-h", header.offsetHeight + "px"); };
    setHeight();
    window.addEventListener("resize", setHeight);
  }

  // Print only the programme
  var print = document.querySelector(".pg-print");
  if (print) {
    print.addEventListener("click", function () {
      root.classList.add("print-programme");
      window.print();
    });
    window.addEventListener("afterprint", function () { root.classList.remove("print-programme"); });
  }
})();

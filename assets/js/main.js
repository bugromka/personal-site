// Запасные иконки, если внешние картинки недоступны
document.querySelectorAll("img[data-fallback]").forEach(function (img) {
  function swap() {
    if (!img.parentNode) return;
    var el = document.createElement("span");
    el.className = "img-fallback";
    el.textContent = img.getAttribute("data-fallback");
    el.setAttribute("role", "img");
    el.setAttribute("aria-label", img.alt || "");
    if (img.classList.contains("hero__avatar")) {
      el.classList.add("hero__avatar", "hero__avatar--fallback");
      el.removeAttribute("style");
    }
    img.parentNode.replaceChild(el, img);
  }

  if (img.complete && img.naturalWidth === 0) {
    swap();
  } else {
    img.addEventListener("error", swap, { once: true });
  }
});

// Переключатель сохраняет выбор между страницами; без JS сайт остаётся светлым.
(function () {
  var button = document.querySelector(".theme-toggle");
  if (!button) return;
  button.hidden = false;
  function sync() {
    var dark = document.documentElement.dataset.theme === "dark";
    button.setAttribute("aria-pressed", String(dark));
    button.setAttribute(
      "aria-label",
      dark ? "Включить светлую тему" : "Включить тёмную тему",
    );
    button.textContent = dark ? "Светлая тема" : "Тёмная тема";
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = dark ? "#221e30" : "#7260c2";
  }
  button.addEventListener("click", function () {
    var theme =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", theme);
    } catch (_) {
      /* Storage is optional. */
    }
    sync();
  });
  window.addEventListener("storage", function (event) {
    if (event.key !== "theme" && event.key !== null) return;
    document.documentElement.dataset.theme =
      event.newValue === "dark" ? "dark" : "light";
    sync();
  });
  sync();
})();

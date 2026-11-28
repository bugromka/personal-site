// Выполняется до CSS: сохранённая тема применяется без вспышки светлого фона.
(function () {
  try {
    if (localStorage.getItem("theme") === "dark") {
      document.documentElement.dataset.theme = "dark";
    }
  } catch (_) {
    // Сайт работает и при запрете доступа к хранилищу.
  }
})();

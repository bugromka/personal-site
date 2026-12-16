// The complete archive remains available without JavaScript or network requests.
(function () {
  var filters = document.querySelector(".portfolio-filters");
  if (!filters) return;
  var buttons = Array.from(filters.querySelectorAll("button[data-filter]"));
  var cards = Array.from(document.querySelectorAll(".portfolio-card"));
  var groups = Array.from(document.querySelectorAll(".portfolio-group"));
  var count = document.querySelector(".portfolio-count");
  function select(category) {
    if (!buttons.some(function (button) { return button.dataset.filter === category; })) category = "all";
    var shown = 0;
    var documents = 0;
    cards.forEach(function (card) {
      card.hidden = category !== "all" && card.dataset.category !== category;
      if (!card.hidden) {
        shown += 1;
        documents += card.querySelectorAll(".portfolio-card__documents a").length;
      }
    });
    groups.forEach(function (group) {
      group.hidden = category !== "all" && group.dataset.category !== category;
    });
    buttons.forEach(function (button) {
      button.setAttribute("aria-pressed", String(button.dataset.filter === category));
    });
    count.textContent = "Карточек: " + shown + " · документов: " + documents;
  }
  filters.addEventListener("click", function (event) {
    var button = event.target.closest("button[data-filter]");
    if (button) select(button.dataset.filter);
  });
  filters.hidden = false;
  select("all");
})();

// Client-side search for the article grid on index.html
(function () {
  var input = document.getElementById("search");
  if (!input) return;
  var cards = Array.prototype.slice.call(document.querySelectorAll(".card[data-search]"));
  var noResults = document.getElementById("no-results");
  input.addEventListener("input", function () {
    var q = input.value.trim().toLowerCase();
    var visible = 0;
    cards.forEach(function (card) {
      var show = !q || card.getAttribute("data-search").indexOf(q) !== -1;
      card.style.display = show ? "" : "none";
      if (show) visible++;
    });
    if (noResults) noResults.hidden = visible !== 0;
  });
})();

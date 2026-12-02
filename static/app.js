document.addEventListener("DOMContentLoaded", function () {
  var search = document.getElementById("expense-search");
  if (search) {
    var rows = Array.prototype.slice.call(document.querySelectorAll("#expense-table tbody tr"));
    var count = document.getElementById("expense-count");
    var noResults = document.getElementById("no-search-results");

    search.addEventListener("input", function () {
      var term = search.value.trim().toLocaleLowerCase();
      var visible = 0;

      rows.forEach(function (row) {
        var matches = row.dataset.search.toLocaleLowerCase().indexOf(term) !== -1;
        row.hidden = !matches;
        if (matches) visible += 1;
      });

      count.textContent = visible + (visible === 1 ? " expense" : " expenses");
      noResults.hidden = visible !== 0;
    });
  }

  document.querySelectorAll("[data-auto-submit] input[type='month']").forEach(function (input) {
    input.addEventListener("change", function () {
      input.form.requestSubmit();
    });
  });

  var amount = document.querySelector("input[name='amount']");
  var preview = document.getElementById("amount-preview");
  if (amount && preview) {
    var currency = new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR"
    });

    var updatePreview = function () {
      var value = Number(amount.value);
      preview.textContent = Number.isFinite(value) && value > 0
        ? "Preview: " + currency.format(value)
        : "";
    };

    amount.addEventListener("input", updatePreview);
    updatePreview();
  }
});

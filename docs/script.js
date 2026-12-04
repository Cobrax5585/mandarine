(() => {
  const search = document.querySelector("#format-search");
  const count = document.querySelector("#format-count");
  const cards = [...document.querySelectorAll(".format-category")];
  const filters = [...document.querySelectorAll(".filter")];
  let activeCategory = "all";

  const updateCatalog = () => {
    const term = search.value.trim().toLocaleLowerCase("fr");
    let visibleCount = 0;

    cards.forEach((card) => {
      const categoryMatches =
        activeCategory === "all" || card.dataset.category === activeCategory;
      const entries = [...card.querySelectorAll(".extension-list li")];
      let categoryVisibleCount = 0;

      entries.forEach((entry) => {
        const matches = categoryMatches &&
          entry.textContent.toLocaleLowerCase("fr").includes(term);
        entry.hidden = !matches;
        if (matches) {
          visibleCount += 1;
          categoryVisibleCount += 1;
        }
      });

      card.hidden = categoryVisibleCount === 0;
      if (term || activeCategory !== "all") {
        card.open = categoryVisibleCount > 0;
      }
    });

    count.textContent = `${visibleCount} extension${visibleCount === 1 ? "" : "s"} affichée${visibleCount === 1 ? "" : "s"}`;
  };

  search.addEventListener("input", updateCatalog);
  filters.forEach((filter) => {
    filter.addEventListener("click", () => {
      activeCategory = filter.dataset.filter;
      filters.forEach((button) => {
        const selected = button === filter;
        button.classList.toggle("is-active", selected);
        button.setAttribute("aria-pressed", String(selected));
      });
      updateCatalog();
    });
  });

  updateCatalog();
})();

const selector = document.querySelector("#languages");
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && selector.open) {
    selector.open = false;
    selector.querySelector("summary").focus();
  }
});
document.addEventListener("click", event => {
  if (!selector.contains(event.target)) selector.open = false;
});
if (document.body.dataset.view === "privacy") {
  function keepSection() {
    const fragment = location.hash;
    for (const link of selector.querySelectorAll("[data-locale]")) {
      const address = new URL(link.href);
      address.hash = fragment;
      link.href = address.href;
    }
  }
  keepSection();
  addEventListener("hashchange", keepSection);
}

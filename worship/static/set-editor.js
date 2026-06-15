const list = document.querySelector("#set-songs");
let dragged = null;
list?.addEventListener("dragstart", event => {
  dragged = event.target.closest("[data-entry-id]");
  dragged?.classList.add("dragging");
});
list?.addEventListener("dragend", async () => {
  dragged?.classList.remove("dragging");
  dragged = null;
  const ids = [...list.querySelectorAll("[data-entry-id]")].map(item => Number(item.dataset.entryId));
  await fetch(list.dataset.reorderUrl, {
    method: "POST",
    headers: {"Content-Type":"application/json", "X-CSRFToken":document.querySelector('meta[name="csrf-token"]').content},
    body: JSON.stringify(ids)
  });
});
list?.addEventListener("dragover", event => {
  event.preventDefault();
  const target = event.target.closest("[data-entry-id]");
  if (!dragged || !target || dragged === target) return;
  const after = event.clientY > target.getBoundingClientRect().top + target.offsetHeight / 2;
  list.insertBefore(dragged, after ? target.nextSibling : target);
});


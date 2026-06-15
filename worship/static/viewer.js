const select = document.querySelector("#song-select");
const panel = document.querySelector("#song-panel");
select?.addEventListener("change", () => {
  const template = document.querySelector(`#song-${CSS.escape(select.value)}`);
  panel.replaceChildren(template ? template.content.cloneNode(true) : document.createElement("p"));
});


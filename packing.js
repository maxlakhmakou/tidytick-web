(() => {
  const panel = document.querySelector(".packing");
  if (!panel) return;
  const list = panel.querySelector("ul");
  const output = panel.querySelector("output");
  const success = panel.querySelector("[data-success]");
  const fallback = panel.querySelector("[data-fallback]");
  const editor = panel.querySelector("template").content.querySelector("input");
  const format = new Intl.NumberFormat(document.documentElement.lang);
  const items = () => [...list.children].filter(row => row.querySelector("input[type=text]").value.trim());

  function refresh() {
    success.hidden = true;
    fallback.hidden = true;
    const rows = items();
    const completed = rows.filter(row => row.querySelector("input[type=checkbox]").checked);
    output.value = format.format(completed.length) + " / " + format.format(rows.length);
    panel.querySelector("[data-copy]").disabled = rows.length === 0;
    panel.querySelector("[data-reset]").disabled = completed.length === 0;
    for (const row of list.children) {
      const field = row.querySelector("input[type=text]");
      const box = row.querySelector("input[type=checkbox]");
      box.setAttribute("aria-label", field.value.trim() || field.placeholder);
      box.disabled = !field.value.trim();
      if (box.disabled) box.checked = false;
    }
  }

  function edit(row, title) {
    const field = editor.cloneNode();
    field.value = title;
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = row.querySelector("input")?.checked || false;
    row.replaceChildren(box, field);
    return field;
  }

  for (const row of list.children) edit(row, row.querySelector("span").textContent);
  list.addEventListener("input", refresh);
  panel.querySelector("[data-add]").addEventListener("click", () => {
    const blank = [...list.querySelectorAll("input[type=text]")].find(field => !field.value.trim());
    if (blank) return blank.focus();
    const row = list.appendChild(document.createElement("li"));
    edit(row, "").focus();
    refresh();
  });
  panel.querySelector("[data-reset]").addEventListener("click", () => {
    for (const box of list.querySelectorAll("input[type=checkbox]")) box.checked = false;
    refresh();
    list.querySelector("input[type=checkbox]:enabled")?.focus();
  });
  panel.querySelector("[data-copy]").addEventListener("click", async () => {
    const text = items().map(row => {
      const marker = row.querySelector("input[type=checkbox]").checked ? "[x]" : "[ ]";
      return "- " + marker + " " + row.querySelector("input[type=text]").value.trim();
    }).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      fallback.hidden = true;
      success.hidden = false;
    } catch {
      success.hidden = true;
      fallback.hidden = false;
      const area = fallback.querySelector("textarea");
      area.value = text;
      area.focus();
      area.select();
    }
  });
  panel.querySelector(".pack-actions").hidden = false;
  refresh();
})();

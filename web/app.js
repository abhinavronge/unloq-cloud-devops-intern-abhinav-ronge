const api = window.SHELF_API;
const list = document.getElementById("links");
const form = document.getElementById("add");
const status = document.getElementById("status");

function showStatus(message) {
  status.textContent = message;
}

function render(links) {
  list.replaceChildren();
  if (links.length === 0) {
    const empty = document.createElement("li");
    empty.className = "empty";
    empty.textContent = "No links yet.";
    list.append(empty);
    return;
  }
  for (const link of links) {
    const item = document.createElement("li");
    const anchor = document.createElement("a");
    anchor.href = link.url;
    anchor.textContent = link.title;
    anchor.rel = "noopener noreferrer";
    anchor.target = "_blank";
    const meta = document.createElement("span");
    meta.className = "meta";
    meta.textContent = new Date(link.created_at).toLocaleString();
    item.append(anchor, meta);
    list.append(item);
  }
}

async function load() {
  try {
    const response = await fetch(`${api}/links`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    render(await response.json());
    showStatus("");
  } catch (error) {
    showStatus(`Couldn't load links (${error.message}).`);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  try {
    const response = await fetch(`${api}/links`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: data.get("url"), title: data.get("title") }),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    form.reset();
    await load();
  } catch (error) {
    showStatus(`Couldn't save the link (${error.message}).`);
  }
});

load();

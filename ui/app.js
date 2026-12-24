const $ = (id) => document.getElementById(id);
const invoke = (name, args) => window.__TAURI__.core.invoke(name, args);
const saved = new Set(JSON.parse(localStorage.getItem("favorites") || "[]"));
let items = [],
  current,
  favorites = false,
  timer,
  working = false;
function notice(message, delay = 4500) {
  clearTimeout(timer);
  $("notice").textContent = String(message);
  $("notice").hidden = false;
  if (delay) timer = setTimeout(() => ($("notice").hidden = true), delay);
}
function fail(e) {
  notice(String(e), 9500);
}
function imported(entry) {
  return { ...entry, game: "My imports", tags: ["Personal"], local: true };
}
function options(id, values) {
  const el = $(id),
    old = el.value;
  el.length = 1;
  for (const v of [...new Set(values)].sort()) el.add(new Option(v, v));
  el.value = old;
}
function filters() {
  options(
    "games",
    items.map((i) => i.game),
  );
  options(
    "tags",
    items.flatMap((i) => i.tags),
  );
}
async function load(el, item, small) {
  try {
    const src = item.local
      ? await invoke("preview", { id: item.id, small })
      : "art/" + item.id + ".png";
    if (!small && item !== current) return;
    el.src = src;
  } catch (e) {
    fail("Cannot load " + item.title + ". " + e);
  }
}
const thumbnails = new IntersectionObserver((entries) => {
  for (const entry of entries)
    if (entry.isIntersecting) {
      const el = entry.target;
      thumbnails.unobserve(el);
      load(el, el.item, true);
    }
});
function render() {
  const words = $("search").value.toLowerCase().trim().split(/\s+/);
  const results = items.filter(
    (i) =>
      (!favorites || saved.has(i.id)) &&
      (!$("games").value || i.game === $("games").value) &&
      (!$("tags").value || i.tags.includes($("tags").value)) &&
      words.every((w) =>
        [i.title, i.game, ...i.tags].join(" ").toLowerCase().includes(w),
      ),
  );
  $("all").setAttribute("aria-pressed", !favorites);
  $("favs").setAttribute("aria-pressed", favorites);
  $("heading").textContent = favorites ? "Favorites" : "Wallpapers";
  $("count").textContent = results.length;
  $("empty").hidden = !!results.length;
  $("hint").textContent =
    favorites && !saved.size
      ? "Use the heart on a wallpaper to save it here."
      : "Try another search or clear the filters.";
  thumbnails.disconnect();
  $("grid").replaceChildren();
  for (const item of results) {
    const card = document.createElement("button");
    card.className = "card";
    card.item = item;
    const img = document.createElement("img");
    img.alt = "";
    img.item = item;
    const name = document.createElement("b"),
      game = document.createElement("small");
    name.textContent = item.title;
    game.textContent = item.game;
    card.append(img, name, game);
    card.onclick = () => select(item);
    $("grid").append(card);
    thumbnails.observe(img);
  }
  select(results.includes(current) ? current : results[0]);
}
function select(item) {
  $("hero").hidden = !item;
  if (!item) {
    current = null;
    return;
  }
  for (const b of $("grid").children)
    b.setAttribute("aria-pressed", b.item === item);
  $("like").setAttribute("aria-pressed", saved.has(item.id));
  if (current === item) return;
  current = item;
  $("title").textContent = item.title;
  $("game").textContent = item.game;
  $("category").textContent = item.tags[0];
  $("art").removeAttribute("src");
  $("dims").textContent = "Loading…";
  $("zoom").disabled = $("apply").disabled = true;
  $("art").onload = () => {
    $("dims").textContent =
      (item.width || $("art").naturalWidth) +
      " × " +
      (item.height || $("art").naturalHeight);
    $("zoom").disabled = false;
    $("apply").disabled = working;
  };
  $("art").onerror = () => fail("Image unavailable. Check the local library.");
  load($("art"), item, false);
}
function reset(fav = false) {
  favorites = fav;
  $("games").value = $("tags").value = $("search").value = "";
  render();
}
$("all").onclick = $("reset").onclick = () => reset();
$("favs").onclick = () => reset(true);
$("search").oninput = $("tags").onchange = $("games").onchange = render;
$("like").onclick = () => {
  const id = current.id;
  if (saved.has(id)) saved.delete(id);
  else saved.add(id);
  localStorage.setItem("favorites", JSON.stringify([...saved]));
  render();
};
$("zoom").onclick = () => {
  const pic = $("viewer").querySelector("img");
  pic.src = $("art").src;
  pic.alt = current.title;
  $("viewer").showModal();
};
$("viewer").onclick = () => $("viewer").close();
$("add").onclick = async () => {
  $("add").disabled = true;
  try {
    const entry = await invoke("import_image");
    if (entry) {
      const item = imported(entry);
      items.unshift(item);
      filters();
      reset();
      select(item);
      notice("Added to your local library");
    }
  } catch (e) {
    fail("Import failed. " + e);
  } finally {
    $("add").disabled = false;
  }
};
function screenSize() {
  return {
    width: Math.round(screen.width * devicePixelRatio),
    height: Math.round(screen.height * devicePixelRatio),
  };
}
$("apply").onclick = async () => {
  const item = current;
  working = $("apply").disabled = true;
  notice("Preparing " + item.title + "…", 0);
  try {
    await invoke("apply", {
      id: item.id,
      ...screenSize(),
      fit: $("fit").value === "fit",
    });
    notice("Wallpaper set to " + item.title);
  } catch (e) {
    fail("Could not set wallpaper. " + e);
  } finally {
    working = false;
    $("apply").disabled = $("zoom").disabled;
  }
};
async function start() {
  items = await (await fetch("catalog.json")).json();
  filters();
  render();
  if (window.__TAURI__) {
    const entries = await invoke("library");
    items.push(...entries.map(imported));
    filters();
    render();
  }
}
start().catch(fail);

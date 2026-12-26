const $ = (id) => document.getElementById(id);
const invoke = (name, args) => window.__TAURI__.core.invoke(name, args);
const saved = new Set(JSON.parse(localStorage.getItem("favorites") || "[]"));
let photoView = false,
  castOnly = false,
  gamesView = false,
  results = [],
  items = [],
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
    items.filter((i) => !photoView || i.photo).map((i) => i.game),
  );
  options(
    "tags",
    items.filter((i) => !photoView || i.photo).flatMap((i) => i.tags),
  );
}
async function load(el, item, small) {
  try {
    const src = item.local
      ? await invoke("preview", { id: item.id, small })
      : (small ? "thumbs/" : "art/") + item.id + ".jpg";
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
  results = items.filter(
    (i) =>
      (!photoView || i.photo) &&
      (!castOnly || i.character) &&
      (!favorites || saved.has(i.id)) &&
      (gamesView || !$("games").value || i.game === $("games").value) &&
      (gamesView || !$("tags").value || i.tags.includes($("tags").value)) &&
      words.every((w) =>
        [
          i.title,
          i.game,
          i.character,
          i.photo?.location,
          i.photo?.author,
          ...i.tags,
          ...(i.aliases || []),
        ]
          .join(" ")
          .toLowerCase()
          .includes(w),
      ),
  );
  $("cast").hidden = gamesView || photoView;
  $("cast").setAttribute("aria-pressed", castOnly);
  $("photos").setAttribute("aria-pressed", photoView);
  $("all").setAttribute("aria-pressed", !favorites && !gamesView && !photoView);
  $("browse").setAttribute("aria-pressed", gamesView);
  $("games").hidden = $("tags").hidden = gamesView;
  $("grid").classList.toggle("collections", gamesView);
  $("search").placeholder = gamesView
    ? "Search games"
    : photoView
      ? "Search photos"
      : "Search wallpapers";
  $("favs").setAttribute("aria-pressed", favorites);
  $("heading").textContent = photoView
    ? "Photography"
    : gamesView
      ? "Games"
      : favorites
        ? "Favorites"
        : "Wallpapers";
  $("count").textContent = results.length;
  $("empty").hidden = !!results.length;
  $("hint").textContent =
    favorites && !saved.size
      ? "Use the heart on a wallpaper to save it here."
      : "Try another search or clear the filters.";
  thumbnails.disconnect();
  $("grid").replaceChildren();
  const groups = new Map();
  if (gamesView) {
    for (const item of results)
      if (!groups.has(item.game)) groups.set(item.game, item);
    $("count").textContent = groups.size;
  }
  for (const item of gamesView ? groups.values() : results) {
    const card = document.createElement("button");
    card.className = "card";
    card.item = item;
    const img = document.createElement("img");
    img.alt = "";
    img.item = item;
    img.style.objectPosition = "50% " + (item.focusY ?? 50) + "%";
    const name = document.createElement("b"),
      game = document.createElement("small");
    name.textContent = item.title;
    game.textContent = item.game;
    card.append(img, name, game);
    if (gamesView) {
      const n = items.filter((i) => i.game === item.game).length;
      name.textContent = item.game;
      game.textContent = n === 1 ? "1 wallpaper" : n + " wallpapers";
    }
    card.onclick = () => {
      if (gamesView) {
        gamesView = false;
        $("games").value = item.game;
        $("search").value = "";
        render();
      }
      select(item);
      window.scrollTo({
        top: 0,
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? "instant"
          : "smooth",
      });
    };
    $("grid").append(card);
    thumbnails.observe(img);
  }
  select(gamesView ? null : results.includes(current) ? current : results[0]);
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
  $("position").textContent =
    results.indexOf(item) + 1 + " / " + results.length;
  document.querySelector(".pager").hidden =
    $("shuffle").hidden =
    $("back").hidden =
    $("forward").hidden =
      results.length < 2;
  document.documentElement.style.setProperty(
    "--lilac",
    item.accent || "#c6b6ff",
  );
  if (current === item) return;
  current = item;
  $("title").textContent = item.title;
  $("game").textContent = item.game;
  $("hero").classList.toggle("photograph", !!item.photo);
  $("category").textContent = item.photo
    ? item.photo.location
    : item.local
      ? "Personal"
      : item.character
        ? item.character + " · Character art"
        : "AI illustration";
  $("credit").hidden = !item.photo;
  $("credit").querySelector("span").textContent = item.photo?.author || "";
  $("art").alt = item.title;
  $("art").style.objectPosition = "50% " + (item.focusY ?? 50) + "%";
  $("art").removeAttribute("src");
  $("dims").textContent = "Loading…";
  $("frame").disabled = $("zoom").disabled = $("apply").disabled = true;
  $("art").onload = () => {
    $("dims").textContent =
      (item.width || $("art").naturalWidth) +
      " × " +
      (item.height || $("art").naturalHeight);
    if ($("viewer").open) updatePreview();
    $("frame").disabled = $("zoom").disabled = false;
    $("apply").disabled = working;
  };
  $("art").onerror = () => fail("Image unavailable. Check the local library.");
  load($("art"), item, false);
}
function move(step) {
  if (!current || results.length < 2) return;
  select(
    results[
      (results.indexOf(current) + step + results.length) % results.length
    ],
  );
}
$("previous").onclick = $("back").onclick = () => move(-1);
$("next").onclick = $("forward").onclick = () => move(1);
$("shuffle").onclick = () =>
  move(1 + Math.floor(Math.random() * (results.length - 1)));
document.addEventListener("keydown", (e) => {
  if (
    $("details").open ||
    $("framing").open ||
    e.target.matches("input,select") ||
    e.altKey ||
    e.metaKey ||
    e.ctrlKey ||
    !current
  )
    return;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    move(e.key === "ArrowLeft" ? -1 : 1);
    if (!$("viewer").open) window.scrollTo(0, 0);
  }
});
$("credit").onclick = () => {
  const p = current.photo;
  $("photo-title").textContent = current.title;
  const list = $("details").querySelector("dl");
  list.replaceChildren();
  for (const [term, value] of Object.entries({
    Photographer: p.author,
    Location: p.location,
    Original: p.original,
    Source: decodeURI(p.source),
    License: p.license,
    Terms: p.licenseUrl,
    File: (p.changes || "Original JPEG.") + " Desktop export adjusts size and framing.",
  })) {
    if (!value) continue;
    const label = document.createElement("dt"),
      description = document.createElement("dd");
    label.textContent = term;
    description.textContent = value;
    list.append(label, description);
  }
  $("details").showModal();
};
function reset(fav = false, browse = false, photos = false) {
  castOnly = false;
  photoView = photos;
  filters();
  gamesView = browse;
  document.documentElement.style.removeProperty("--lilac");
  window.scrollTo(0, 0);
  favorites = fav;
  $("games").value = $("tags").value = $("search").value = "";
  render();
}
$("cast").onclick = () => {
  castOnly = !castOnly;
  render();
};
$("photos").onclick = () => reset(false, false, true);
$("all").onclick = $("reset").onclick = () => reset();
$("browse").onclick = () => reset(false, true);
$("favs").onclick = () => reset(true);
$("search").oninput = $("tags").onchange = $("games").onchange = render;
$("like").onclick = () => {
  const id = current.id;
  if (saved.has(id)) saved.delete(id);
  else saved.add(id);
  localStorage.setItem("favorites", JSON.stringify([...saved]));
  render();
};
function updatePreview() {
  const pic = $("viewer").querySelector("img");
  pic.src = $("art").src;
  pic.alt = current.title;
}
$("zoom").onclick = () => {
  updatePreview();
  $("viewer").showModal();
};
$("viewer").onclick = (event) => {
  if (!event.target.closest("#back,#forward")) $("viewer").close();
};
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
let monitorSize;
async function refreshMonitor() {
  // Read physical pixels again after moving between displays or changing zoom.
  const size = window.__TAURI__
    ? await invoke("display_size").catch(() => null)
    : null;
  monitorSize = size?.[0] && size[1] ? { width: size[0], height: size[1] } : null;
}
function screenSize() {
  if (monitorSize) return monitorSize;
  return {
    width: Math.round(screen.width * devicePixelRatio),
    height: Math.round(screen.height * devicePixelRatio),
  };
}
function framing() {
  const { width, height } = screenSize();
  const art = $("art");
  const ratio =
    (current.width || art.naturalWidth) / (current.height || art.naturalHeight);
  const horizontal = ratio > width / height;
  const key =
    (current.photo || current.local ? "frame:" : "frame:sunset:") +
    current.id +
    ":" +
    width +
    "x" +
    height;
  const preferred = horizontal
    ? (current.focusX ?? 50)
    : (current.focusY ?? 50);
  return {
    width,
    height,
    key,
    horizontal,
    preferred,
    focus: Number(localStorage.getItem(key) ?? preferred),
    cropped: Math.abs(ratio - width / height) > 0.002,
  };
}
function updateFrame() {
  const fit = $("mode").value === "fit";
  const img = $("proof").firstElementChild;
  img.style.objectFit = fit ? "contain" : "cover";
  img.style.objectPosition = ($("focus").value + "% ").repeat(2);
  const disabled = fit || !framing().cropped;
  $("focus").disabled = $("recenter").disabled = disabled;
}
$("frame").onclick = async () => {
  await refreshMonitor();
  if ($("frame").disabled || $("framing").open) return;
  const { width, height, horizontal, focus } = framing();
  $("frame-title").textContent =
    "Desktop preview  ·  " + width + " × " + height;
  $("proof").style.width =
    Math.min(innerWidth * 0.82, (innerHeight * 0.69 * width) / height) + "px";
  $("proof").style.aspectRatio = width + "/" + height;
  $("proof").firstElementChild.src = $("art").src;
  $("offset").firstElementChild.textContent = horizontal
    ? "Left / right"
    : "Up / down";
  $("focus").value = focus;
  $("mode").value = $("fit").value;
  updateFrame();
  $("framing").showModal();
};
$("mode").onchange = $("focus").oninput = updateFrame;
$("recenter").onclick = () => {
  $("focus").value = framing().preferred;
  updateFrame();
};
$("saveFrame").onclick = () => {
  localStorage.setItem(framing().key, $("focus").value);
  $("fit").value = $("mode").value;
  $("framing").close();
};
$("apply").onclick = async () => {
  const item = current;
  working = $("apply").disabled = true;
  notice("Preparing " + item.title + "…", 0);
  try {
    await refreshMonitor();
    if (current !== item) {
      notice("Selection changed. Choose Set wallpaper again.");
      return;
    }
    await invoke("apply", {
      id: item.id,
      ...screenSize(),
      focus: $("fit").value === "fit" ? 50 : framing().focus,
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
    showVersion().catch(fail);
    checkUpdate();
    setInterval(checkUpdate, 6 * 60 * 60 * 1000);
    const entries = await invoke("library");
    items.push(...entries.map(imported));
    filters();
    render();
  }
}
async function showVersion() {
  const version = await invoke("version");
  $("version").textContent = "v" + version;
  // Nothing is stored yet after a first installation.
  if (localStorage.length && localStorage.getItem("version") !== version)
    notice("Stillvale was updated to version " + version, 9500);
  localStorage.setItem("version", version);
}
async function checkUpdate() {
  // Updates install themselves. This only finds one if they can't.
  const version = await invoke("check_update").catch(() => null);
  if (!version) return;
  $("update").title = "Install Stillvale " + version;
  $("update").hidden = false;
}
$("update").onclick = async () => {
  $("update").disabled = true;
  notice("Downloading the update. Stillvale will reopen when it is ready.", 0);
  try {
    await invoke("install_update");
  } catch (e) {
    fail("Update failed. " + e);
    $("update").disabled = false;
  }
};
start().catch(fail);

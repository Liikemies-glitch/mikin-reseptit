const state = {
  data: null,
  query: "",
  activeId: null,
};

const els = {
  indexView: document.getElementById("indexView"),
  indexRows: document.getElementById("indexRows"),
  detailView: document.getElementById("detailView"),
  filter: document.getElementById("filter"),
  count: document.getElementById("count"),
  emptyState: document.getElementById("emptyState"),
  footerNote: document.getElementById("footerNote"),
  backBtn: document.getElementById("backBtn"),
  agentCopyBtn: document.getElementById("agentCopyBtn"),
};

const SECTION_ORDER = ["paaruuat", "aamupalat", "jalkiruoat", "kastikkeet"];

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatInlineMarkdown(text) {
  return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

function findRecipe(id) {
  for (const section of state.data.sections) {
    if (section.id === id && section.table) return { type: "table", section };
    const recipe = (section.recipes || []).find((r) => r.id === id);
    if (recipe) return { type: "recipe", section, recipe };
  }
  return null;
}

function matchesQuery(row, query) {
  if (!query) return true;
  const hay = [row.section, row.title, row.meta, row.macros]
    .join(" ")
    .toLocaleLowerCase("fi");
  return hay.includes(query);
}

function sectionRank(sectionId) {
  const idx = SECTION_ORDER.indexOf(sectionId);
  return idx === -1 ? SECTION_ORDER.length : idx;
}

function sortedIndexRows(query) {
  return state.data.index
    .filter((row) => row.id !== "perusarvot" && !String(row.title || "").toLowerCase().includes("perusravinto"))
    .filter((row) => matchesQuery(row, query))
    .slice()
    .sort((a, b) => {
      const bySection = sectionRank(a.sectionId) - sectionRank(b.sectionId);
      if (bySection !== 0) return bySection;
      const ra = typeof a.rating === "number" ? a.rating : -1;
      const rb = typeof b.rating === "number" ? b.rating : -1;
      if (ra !== rb) return rb - ra;
      return 0;
    });
}

function imageSrc(src) {
  // Encode spaces/unicode in filenames for GitHub Pages; then escape for HTML attrs.
  return escapeHtml(encodeURI(src));
}

function renderThumb(src, title = "") {
  if (!src) {
    return `
    <div class="cell cell--thumb">
      <span class="thumb thumb--pending" aria-hidden="true">Kuva<br />tulossa</span>
    </div>`;
  }
  const alt = title ? escapeHtml(title) : "";
  return `
    <div class="cell cell--thumb">
      <img
        class="thumb"
        src="${imageSrc(src)}"
        alt="${alt}"
        loading="lazy"
        decoding="async"
      />
    </div>`;
}

function renderGallery(images, title) {
  if (!images || !images.length) return "";
  const main = images[0];
  const thumbs =
    images.length > 1
      ? `<div class="detail__thumbs" role="list">
          ${images
            .map(
              (src, i) => `
            <button
              class="detail__thumb${i === 0 ? " is-active" : ""}"
              type="button"
              role="listitem"
              data-gallery-src="${imageSrc(src)}"
              aria-label="${escapeHtml(title)} — kuva ${i + 1}"
              aria-pressed="${i === 0 ? "true" : "false"}"
            >
              <img src="${imageSrc(src)}" alt="${escapeHtml(title)} — kuva ${i + 1}" loading="lazy" decoding="async" />
            </button>`
            )
            .join("")}
        </div>`
      : "";
  return `
    <figure class="detail__gallery">
      <img
        class="detail__photo"
        src="${imageSrc(main)}"
        alt="${escapeHtml(title)}"
        decoding="async"
      />
      ${thumbs}
    </figure>`;
}

function renderRecipeRow(row) {
  const rating =
    typeof row.rating === "number" ? String(row.rating) : "—";
  return `
      <button
        class="index__row"
        type="button"
        data-id="${escapeHtml(row.id)}"
        aria-label="${escapeHtml(row.title)}"
      >
        ${renderThumb(row.image, row.title)}
        <div class="cell cell--rating">${rating}</div>
        <div class="cell cell__title">${escapeHtml(row.title)}</div>
        <div class="cell">${escapeHtml(row.meta || "—")}</div>
        <div class="cell">${escapeHtml(row.macros || "—")}</div>
        <div class="cell"><span class="dot" aria-hidden="true"></span></div>
      </button>`;
}

function renderIndexList() {
  const query = state.query.trim().toLocaleLowerCase("fi");
  const rows = sortedIndexRows(query);

  els.count.textContent = `${rows.length} / ${state.data.index.length}`;
  els.emptyState.hidden = rows.length > 0;

  const groups = [];
  let current = null;
  for (const row of rows) {
    if (!current || current.sectionId !== row.sectionId) {
      current = {
        sectionId: row.sectionId,
        section: row.section,
        rows: [],
      };
      groups.push(current);
    }
    current.rows.push(row);
  }

  els.indexRows.innerHTML = groups
    .map((group) => {
      const heading = `
      <div class="index__section" role="presentation">
        <h2 class="index__section-title">${escapeHtml(group.section)}</h2>
      </div>`;
      return heading + group.rows.map((row) => renderRecipeRow(row)).join("");
    })
    .join("");
}

function renderTable(section) {
  const { headers, rows } = section.table;
  return `
    <h1 class="detail__title">${escapeHtml(section.name)}</h1>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>${headers.map((h) => `<th>${formatInlineMarkdown(h)}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${rows
            .map(
              (row) =>
                `<tr>${row
                  .map((cell) => `<td>${formatInlineMarkdown(cell)}</td>`)
                  .join("")}</tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
}

function renderBlock(block) {
  const label = escapeHtml(block.label || "");
  const content = block.content
    ? `<p class="detail__text">${formatInlineMarkdown(block.content)}</p>`
    : "";
  const items =
    block.items && block.items.length
      ? `<ul class="detail__list">${block.items
          .map((item) => `<li>${formatInlineMarkdown(item)}</li>`)
          .join("")}</ul>`
      : "";
  const steps =
    block.steps && block.steps.length
      ? `<ol class="detail__steps">${block.steps
          .map((step) => `<li>${formatInlineMarkdown(step)}</li>`)
          .join("")}</ol>`
      : "";

  if (block.type === "paragraph") {
    return `<div class="detail__block"><p class="detail__text">${formatInlineMarkdown(
      block.content
    )}</p></div>`;
  }

  return `
    <div class="detail__block">
      ${label ? `<p class="detail__label">${label}</p>` : ""}
      ${content}
      ${items}
      ${steps}
    </div>`;
}

function renderRecipe(section, recipe) {
  const blocks = (recipe.blocks || []).map(renderBlock).join("");
  const rating =
    typeof recipe.rating === "number"
      ? `<p class="detail__rating">Arvosana ${recipe.rating}/10</p>`
      : "";
  const gallery = renderGallery(recipe.images || [], recipe.title);
  return `
    ${rating}
    <h1 class="detail__title">${escapeHtml(recipe.title)}</h1>
    ${gallery}
    ${blocks}`;
}

function recipeIdFromLocation() {
  const params = new URLSearchParams(location.search);
  const fromQuery = params.get("r");
  if (fromQuery) return fromQuery;
  // legacy hash links
  return decodeURIComponent(location.hash.replace(/^#/, ""));
}

function indexHref() {
  return `${location.pathname}`;
}

function detailHref(id) {
  return `${location.pathname}?r=${encodeURIComponent(id)}`;
}

function paintIndex() {
  state.activeId = null;
  els.indexView.hidden = false;
  els.detailView.hidden = true;
  els.detailView.innerHTML = "";
  els.backBtn.hidden = true;
  els.filter.hidden = false;
  els.count.hidden = false;
  document.title = state.data?.brand
    ? `${state.data.brand} — proteiinipainotteiset reseptit`
    : "Mikin Reseptikirja — proteiinipainotteiset reseptit";
  window.scrollTo(0, 0);
}

function paintDetail(id) {
  const found = findRecipe(id);
  if (!found) {
    paintIndex();
    return false;
  }

  state.activeId = id;
  els.indexView.hidden = true;
  els.detailView.hidden = false;
  els.backBtn.hidden = false;
  els.filter.hidden = true;
  els.count.hidden = true;

  els.detailView.innerHTML =
    found.type === "table"
      ? renderTable(found.section)
      : renderRecipe(found.section, found.recipe);

  if (found.type === "recipe") {
    document.title = `${found.recipe.title} — Mikin Reseptikirja`;
  } else {
    document.title = `${found.section.name} — Mikin Reseptikirja`;
  }

  window.scrollTo(0, 0);
  return true;
}

function applyRoute() {
  const id = recipeIdFromLocation();
  if (id) paintDetail(id);
  else paintIndex();
}

function openDetail(id) {
  if (!findRecipe(id)) return;
  const href = detailHref(id);
  if (`${location.pathname}${location.search}` === href) {
    applyRoute();
    return;
  }
  history.pushState({ view: "detail", id }, "", href);
  applyRoute();
}

function goBackToIndex() {
  if (recipeIdFromLocation()) {
    history.back();
    return;
  }
  applyRoute();
}

async function init() {
  const res = await fetch("./recipes.json?v=81");
  state.data = await res.json();

  document.title = state.data.brand
    ? `${state.data.brand} — proteiinipainotteiset reseptit`
    : "Mikin Reseptikirja — proteiinipainotteiset reseptit";
  // Keep static agent URLs in the HTML; only prepend book footer/intro above them.
  const intro = state.data.footer || state.data.intro || "";
  if (intro && els.footerNote) {
    const introEl = document.createElement("p");
    introEl.className = "footer-note__trust";
    introEl.textContent = intro;
    els.footerNote.prepend(introEl);
  }

  // Migrate old #id links into history-friendly ?r=id URLs
  if (!new URLSearchParams(location.search).get("r") && location.hash.length > 1) {
    const legacyId = decodeURIComponent(location.hash.slice(1));
    if (findRecipe(legacyId)) {
      history.replaceState({ view: "detail", id: legacyId }, "", detailHref(legacyId));
    }
  }

  renderIndexList();
  applyRoute();

  els.filter.addEventListener("input", () => {
    state.query = els.filter.value;
    renderIndexList();
  });

  els.indexRows.addEventListener("click", (event) => {
    const row = event.target.closest("[data-id]");
    if (!row) return;
    openDetail(row.dataset.id);
  });

  els.detailView.addEventListener("click", (event) => {
    const thumb = event.target.closest("[data-gallery-src]");
    if (!thumb || !els.detailView.contains(thumb)) return;
    const src = thumb.dataset.gallerySrc;
    const photo = els.detailView.querySelector(".detail__photo");
    if (!photo || !src) return;
    photo.src = src;
    els.detailView.querySelectorAll("[data-gallery-src]").forEach((btn) => {
      const on = btn === thumb;
      btn.classList.toggle("is-active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  });

  els.backBtn.addEventListener("click", goBackToIndex);
  window.addEventListener("popstate", applyRoute);

  if (els.agentCopyBtn) {
    const idleLabel = "Kopioi URL agentille";
    els.agentCopyBtn.addEventListener("click", async () => {
      const url = new URL("./llms.txt", location.href).href;
      try {
        await navigator.clipboard.writeText(url);
      } catch {
        window.prompt("Kopioi tämä URL agentille (ChatGPT / Claude):", url);
        return;
      }
      els.agentCopyBtn.textContent = "Kopioitu — liitä ChatGPT:lle / Claudelle";
      els.agentCopyBtn.classList.add("is-copied");
      window.setTimeout(() => {
        els.agentCopyBtn.textContent = idleLabel;
        els.agentCopyBtn.classList.remove("is-copied");
      }, 2600);
    });
  }
}

init();

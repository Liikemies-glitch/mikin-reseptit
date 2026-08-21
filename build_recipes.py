#!/usr/bin/env python3
"""Parse reseptikirja.md → recipes.json for the static UI."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MD_PATH = ROOT / "reseptikirja.md"
OUT_PATH = ROOT / "recipes.json"
IMAGES_DIR = ROOT / "images"
MANIFEST_PATH = IMAGES_DIR / "manifest.json"
INDEX_HTML_PATH = ROOT / "index.html"
SITEMAP_PATH = ROOT / "sitemap.xml"
STATIC_RECIPE_DIR = ROOT / "r"
SITE_URL = "https://mikinreseptit.fi"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
DEFAULT_OG_IMAGE = f"{SITE_URL}/images/pizza2.webp"

SECTION_IDS = {
    "Pääruoat": "paaruuat",
    "Aamupalat": "aamupalat",
    "Jälkiruoat": "jalkiruoat",
    "Kastikkeet ja soosit": "kastikkeet",
}

# Short / casual filenames → recipe title slug
FILENAME_ALIASES = {
    "pizza": "rahkapohja-pizza",
    "pizza2": "rahkapohja-pizza",
    "piz": "rahkapohja-pizza",
    "joku-piz": "rahkapohja-pizza",
    "joku-pizza": "rahkapohja-pizza",
    "rahkapohja": "rahkapohja-pizza",
    "kebab": "rullakebab",
    "kebabbia": "rullakebab",
    "rullakebab": "rullakebab",
    "moussaka": "kreikkalainen-moussaka",
    "munakoiso": "kreikkalainen-moussaka",
    "curry": "keltainen-curry",
    "lohipasta": "curry-lohipasta",
    "curry-lohipasta": "curry-lohipasta",
    "kalapasta": "curry-lohipasta",
    "tortilla": "kanatortillat",
    "kanatortilla": "kanatortillat",
    "kanatortillat": "kanatortillat",
    "taytteet": "kanatortillat",
    "kauratortilla": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "kaura-tortilla": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "rulla-main": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "rulla-tarjoiluehdotus": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "koko-rulla": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "jauheliha-maustettu": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "valkosipulisoosi": "kauratortilla-jauhelihalla-ja-valkosipulisoosilla",
    "hasselpahkina-ananaspirtelo": "maailman-overein-hasselpahkina-ananassuklaapirtelo",
    "hasselpahkina": "maailman-overein-hasselpahkina-ananassuklaapirtelo",
    "ananaspirtelo": "maailman-overein-hasselpahkina-ananassuklaapirtelo",
    "ananassuklaapirtelo": "maailman-overein-hasselpahkina-ananassuklaapirtelo",
    "herneproteiinipasta-raejuustosoosi": "herneproteiinipasta-kermaisella-raejuustosoosilla",
    "herneproteiinipasta": "herneproteiinipasta-kermaisella-raejuustosoosilla",
    "hernis": "herneproteiinipasta-kermaisella-raejuustosoosilla",
    "raejuustosoosi": "herneproteiinipasta-kermaisella-raejuustosoosilla",
    "jauhelihapata": "mausteinen-jauhelihapata",
    "keema": "intialainen-jauhelihakeema",
    "jauhelihakeema": "intialainen-jauhelihakeema",
    "makaroni": "gluteeniton-makaroonilaatikko-munaton",
    "makaroonilaatikko": "gluteeniton-makaroonilaatikko-munaton",
    "porkkana": "proteiini-porkkanakakku",
    "porkkanakakku": "proteiini-porkkanakakku",
    "appelsiinikana": "appelsiinikana",
    "mikin-maukas-matto": "intialainen-jauhelihakeema",
    "mikin-maukas-matto-2": "intialainen-jauhelihakeema",
    "brownie": "banaanibrownie",
    "banaanibrownie": "banaanibrownie",
    "mustikka": "banaanibrownie",
    "mustikkabrownie": "banaanibrownie",
    "protsku-brownie": "kenganpohjabrownie",
    "protsku": "kenganpohjabrownie",
    "proteiinibrownie": "kenganpohjabrownie",
    "proteiini-brownie": "kenganpohjabrownie",
    "munanvalkuais-suklaakakku": "kenganpohjabrownie",
    "kenganpohjabrownie": "kenganpohjabrownie",
    "kenganpohja": "kenganpohjabrownie",
    "kenganpohja-brownie": "kenganpohjabrownie",
}

# Filename hints that should sort after the main plated shot
IMAGE_SECONDARY_HINTS = (
    "ladonta",
    "taytteet",
    "tayte",
    "ilman",
    "frosting",
    "prep",
    "vaihe",
    "maustettu",
    "tarjoiluehdotus",
)

KNOWN_LABELS = (
    "Ainekset",
    "Valmistus",
    "Makrot",
    "Vinkki",
    "Huom",
    "Soveltuu",
    "Pohja",
    "Kastike",
    "Täytteet (vakio)",
    "Kypsennys",
    "Säilyvyys",
    "Mustikkaversio",
    "Kevennetyt variaatiot",
    "Lisävinkki",
    "Variaatio",
    "Variaatio (kidneypavuilla, vähemmän kaloreita)",
    "Ultimate-versio",
    "Glaze",
    "Kasvatettu glaze (isompi versio, 5 ann)",
    "Lime-jogurttisoosi (muhennosversio)",
    "Kuvat",
)


def slugify(name: str) -> str:
    if name in SECTION_IDS:
        return SECTION_IDS[name]
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_ = "".join(c for c in nfkd if not unicodedata.combining(c))
    ascii_ = ascii_.lower()
    ascii_ = ascii_.replace("ä", "a").replace("ö", "o").replace("å", "a")
    ascii_ = re.sub(r"[^a-z0-9]+", "-", ascii_).strip("-")
    return ascii_ or "section"


def web_path(path: Path) -> str:
    """Repo-relative POSIX path for the static site."""
    rel = path.resolve().relative_to(ROOT)
    return rel.as_posix()


def parse_image_refs(text: str) -> list[str]:
    """Split a Kuvat line / list into image path stems or filenames."""
    parts = re.split(r"[,;\n]+", text)
    out = []
    for part in parts:
        name = part.strip().strip("`").strip()
        if not name:
            continue
        out.append(name)
    return out


def resolve_image_ref(ref: str) -> str | None:
    """Turn a markdown image ref into a site-relative path if the file exists."""
    candidates = []
    raw = Path(ref)
    if raw.is_absolute():
        return None
    if ref.startswith("images/"):
        candidates.append(ROOT / ref)
    else:
        candidates.append(IMAGES_DIR / ref)
        candidates.append(ROOT / ref)
    for cand in candidates:
        if cand.is_file() and cand.suffix.lower() in IMAGE_EXTS:
            return web_path(cand)
    return None


def extract_explicit_images(blocks: list[dict]) -> tuple[list[dict], list[str]]:
    """Pull **Kuvat:** block out of recipe body → image paths."""
    remaining: list[dict] = []
    images: list[str] = []
    for block in blocks:
        if (block.get("label") or "").strip().lower() != "kuvat":
            remaining.append(block)
            continue
        refs: list[str] = []
        if block.get("content"):
            refs.extend(parse_image_refs(block["content"]))
        for item in block.get("items") or []:
            refs.extend(parse_image_refs(item))
        for ref in refs:
            resolved = resolve_image_ref(ref)
            if resolved and resolved not in images:
                images.append(resolved)
    return remaining, images


def load_manifest() -> dict[str, list[str]]:
    if not MANIFEST_PATH.is_file():
        return {}
    try:
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    out: dict[str, list[str]] = {}
    for key, value in data.items():
        slug = slugify(str(key))
        refs = value if isinstance(value, list) else [value]
        paths = []
        for ref in refs:
            resolved = resolve_image_ref(str(ref))
            if resolved and resolved not in paths:
                paths.append(resolved)
        if paths:
            out[slug] = paths
    return out


def stem_match_keys(stem: str) -> list[str]:
    """Possible recipe slugs a filename stem could belong to."""
    base = slugify(stem)
    trimmed = re.sub(r"[-_]?\d+$", "", base).strip("-")
    keys: list[str] = []

    def push(k: str):
        if k and k not in keys:
            keys.append(k)

    push(trimmed)
    push(base)
    if trimmed in FILENAME_ALIASES:
        push(FILENAME_ALIASES[trimmed])
    if base in FILENAME_ALIASES:
        push(FILENAME_ALIASES[base])

    parts = [p for p in trimmed.split("-") if p]
    for part in parts:
        push(part)
        if part in FILENAME_ALIASES:
            push(FILENAME_ALIASES[part])
        # soft contains (kebabbia → kebab)
        for alias, target in FILENAME_ALIASES.items():
            if len(alias) >= 4 and alias in part:
                push(alias)
                push(target)

    for i in range(len(parts)):
        piece = "-".join(parts[i:])
        push(piece)
        if piece in FILENAME_ALIASES:
            push(FILENAME_ALIASES[piece])
    return keys


def resolve_stem_to_slug(stem: str, known_slugs: set[str]) -> str | None:
    candidates = stem_match_keys(stem)
    for key in candidates:
        if key in known_slugs:
            return key
    for key in candidates:
        target = FILENAME_ALIASES.get(key)
        if target and target in known_slugs:
            return target
    # token overlap with known recipe slugs (porkkanakakku → proteiini-porkkanakakku)
    tokens = [t for t in slugify(stem).split("-") if len(t) >= 5]
    for slug in known_slugs:
        for token in tokens:
            if token in slug or slug in token:
                return slug
    return candidates[0] if candidates else None


def image_rank(path: str) -> tuple[int, str]:
    """Prefer plated/finished shots before prep / component photos."""
    name = slugify(Path(path).stem)
    tokens = name.split("-")
    secondary = any(hint in name for hint in IMAGE_SECONDARY_HINTS)
    main_shot = "main" in tokens or "main-kuva" in name
    plated = any(
        h in name
        for h in (
            "ateria",
            "whole-meal",
            "wholemeal",
            "ready-meal",
            "readymeal",
            "lautanen",
            "valmis",
            "koko-rulla",
            "rulla",
        )
    )
    if secondary:
        return (2, path)
    if main_shot:
        return (-1, path)
    if plated:
        return (0, path)
    return (1, path)


def discover_images_by_slug(known_slugs: set[str] | None = None) -> dict[str, list[str]]:
    """Map recipe title slug → image paths from images/ folder layout."""
    known = known_slugs or set()
    by_slug: dict[str, list[str]] = {}
    if not IMAGES_DIR.is_dir():
        return by_slug

    def add(slug: str, path: Path):
        if path.suffix.lower() not in IMAGE_EXTS:
            return
        if path.name.startswith("."):
            return
        web = web_path(path)
        by_slug.setdefault(slug, [])
        if web not in by_slug[slug]:
            by_slug[slug].append(web)

    for path in sorted(IMAGES_DIR.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in IMAGE_EXTS:
            continue
        if path.name.lower() == "manifest.json":
            continue
        rel = path.relative_to(IMAGES_DIR)
        # images/<slug>/file.jpg
        if len(rel.parts) >= 2:
            folder_slug = resolve_stem_to_slug(rel.parts[0], known) or slugify(rel.parts[0])
            folder_slug = FILENAME_ALIASES.get(folder_slug, folder_slug)
            add(folder_slug, path)
            continue
        chosen = resolve_stem_to_slug(path.stem, known)
        if chosen:
            add(chosen, path)

    for slug, paths in by_slug.items():
        by_slug[slug] = sorted(prefer_webp_variants(paths), key=image_rank)
    return by_slug


def prefer_webp_variants(paths: list[str]) -> list[str]:
    """If foo.webp and foo.jpeg both exist, keep only the WebP for delivery."""
    by_stem: dict[str, list[str]] = {}
    for path in paths:
        stem = Path(path).stem.lower()
        by_stem.setdefault(stem, []).append(path)

    preferred: list[str] = []
    for stem_paths in by_stem.values():
        webps = [p for p in stem_paths if Path(p).suffix.lower() == ".webp"]
        if webps:
            preferred.extend(webps)
            continue
        preferred.extend(stem_paths)
    return preferred


def attach_recipe_images(sections: list[dict]) -> None:
    known_slugs = {slugify(r["title"]) for s in sections for r in s["recipes"]}
    discovered = discover_images_by_slug(known_slugs)
    manifest = load_manifest()

    for section in sections:
        for recipe in section["recipes"]:
            blocks, explicit = extract_explicit_images(recipe.get("blocks") or [])
            recipe["blocks"] = blocks
            title_slug = slugify(recipe["title"])
            images: list[str] = []
            for src in (explicit, manifest.get(title_slug, []), discovered.get(title_slug, [])):
                for path in src:
                    if path not in images:
                        images.append(path)
            images = sorted(prefer_webp_variants(images), key=image_rank)
            recipe["images"] = images
            recipe["image"] = images[0] if images else None


def truncate(text: str, limit: int = 48) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def extract_macros(blocks: list[dict]) -> str | None:
    for block in blocks:
        if block.get("label") == "Makrot":
            parts = []
            if block.get("content"):
                parts.append(block["content"])
            if block.get("items"):
                parts.extend(block["items"])
            raw = " · ".join(parts)
            return truncate(raw, 56) if raw else None
    return None


def parse_table(lines: list[str]) -> dict | None:
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells):
            continue
        rows.append(cells)
    if len(rows) < 2:
        return None
    return {"headers": rows[0], "rows": rows[1:]}


def flush_block(blocks: list[dict], label: str | None, content_lines: list[str], items: list[str], steps: list[str]):
    if not label and not content_lines and not items and not steps:
        return
    content = "\n".join(content_lines).strip()
    block: dict = {
        "type": "section" if label else "paragraph",
        "label": label or "",
        "content": content,
        "items": items[:],
    }
    if steps:
        block["steps"] = steps[:]
    blocks.append(block)


RATING_RE = re.compile(r"(?:^|\s|[·|])\s*(\d{1,2})\s*/\s*10\b", re.I)


def extract_rating(text: str | None) -> tuple[str | None, int | None]:
    """Pull N/10 out of meta text; return cleaned meta and rating 0–10."""
    if not text:
        return None, None
    match = RATING_RE.search(text)
    if not match:
        return text.strip() or None, None
    value = int(match.group(1))
    if value < 0 or value > 10:
        value = max(0, min(10, value))
    cleaned = (text[: match.start()] + text[match.end() :]).strip(" ·|-")
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned or None, value


def parse_recipe_body(body: str) -> tuple[str | None, list[dict], int | None]:
    lines = body.strip().splitlines()
    meta = None
    rating = None
    blocks: list[dict] = []

    i = 0
    # Leading italic meta lines (annos · N/10)
    while i < len(lines):
        raw = lines[i].strip()
        if not raw:
            i += 1
            continue
        if raw.startswith("*") and raw.endswith("*") and not raw.startswith("**"):
            meta_text = raw.strip("*").strip()
            cleaned, found = extract_rating(meta_text)
            if found is not None:
                rating = found
            if cleaned and not meta:
                meta = cleaned
            elif not meta and cleaned is None and found is None:
                meta = meta_text
            i += 1
            continue
        break

    label = None
    content_lines: list[str] = []
    items: list[str] = []
    steps: list[str] = []

    def start_label(new_label: str):
        nonlocal label, content_lines, items, steps
        flush_block(blocks, label, content_lines, items, steps)
        label = new_label
        content_lines = []
        items = []
        steps = []

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        i += 1

        if stripped == "---":
            continue

        bold = re.match(r"^\*\*(.+?):\*\*\s*(.*)$", stripped)
        if bold:
            lab, rest = bold.group(1).strip(), bold.group(2).strip()
            if lab.lower() == "arvosana":
                try:
                    rating = int(re.search(r"\d{1,2}", rest).group(0))
                except Exception:
                    pass
                continue
            start_label(lab)
            if rest:
                content_lines.append(rest)
            continue

        # Numbered steps under Valmistus (or current label)
        step_m = re.match(r"^(\d+)\.\s+(.+)$", stripped)
        if step_m and (label == "Valmistus" or steps or (label and not items and not content_lines)):
            if label != "Valmistus" and not steps and not label:
                start_label("Valmistus")
            steps.append(step_m.group(2).strip())
            continue

        if stripped.startswith("- "):
            items.append(stripped[2:].strip())
            continue

        if not stripped:
            # blank line: keep paragraph breaks inside content
            if content_lines and content_lines[-1] != "":
                content_lines.append("")
            continue

        content_lines.append(stripped)

    flush_block(blocks, label, content_lines, items, steps)

    # Drop empty trailing paragraph blocks
    blocks = [
        b
        for b in blocks
        if b.get("content") or b.get("items") or b.get("steps") or b.get("label")
    ]

    return meta, blocks, rating


def parse_markdown(text: str) -> dict:
    # Drop title + intro + TOC; split on ## sections
    parts = re.split(r"^## ", text, flags=re.M)
    header = parts[0]
    title_m = re.search(r"^#\s+(.+)$", header, re.M)
    title = title_m.group(1).strip() if title_m else "Mikin Reseptikirja"
    brand = "Mikin Reseptikirja"
    intro_lines = []
    for line in header.splitlines():
        if line.startswith("#") or line.startswith("---") or line.startswith("##"):
            continue
        if line.strip():
            intro_lines.append(line.strip())
    intro = " ".join(intro_lines[:2]) if intro_lines else ""

    sections = []

    for part in parts[1:]:
        lines = part.splitlines()
        if not lines:
            continue
        name = lines[0].strip()
        body = "\n".join(lines[1:])

        if name.lower().startswith("sisällys"):
            continue

        section_id = slugify(name)
        recipes = []
        table = None
        raw = []

        # Split recipes on ###
        if "### " in body or body.lstrip().startswith("### "):
            recipe_parts = re.split(r"^### ", body, flags=re.M)
            preamble = recipe_parts[0].strip()
            if preamble and not preamble.startswith("|"):
                raw = [l for l in preamble.splitlines() if l.strip()]
            for rp in recipe_parts[1:]:
                rlines = rp.splitlines()
                rtitle = rlines[0].strip()
                rbody = "\n".join(rlines[1:])
                meta, blocks, rating = parse_recipe_body(rbody)
                recipes.append(
                    {
                        "title": rtitle,
                        "meta": meta,
                        "blocks": blocks,
                        "rating": rating,
                    }
                )
        else:
            table = parse_table(body.splitlines())
            if not table:
                raw = [l for l in body.splitlines() if l.strip() and l.strip() != "---"]

        sections.append(
            {
                "id": section_id,
                "name": name,
                "recipes": recipes,
                "table": table,
                "raw": raw,
            }
        )

    # Assign recipe ids
    for section in sections:
        for idx, recipe in enumerate(section["recipes"]):
            recipe["id"] = f"{section['id']}-{idx}"

    attach_recipe_images(sections)

    footers = re.findall(
        r"^\*((?:Kaikki reseptit|Kokoelma).+)\*\s*$", text, re.M
    )
    footer = footers[-1] if footers else None

    # Build index
    index = []
    for section in sections:
        if section["id"] == "perusarvot":
            continue
        for recipe in section["recipes"]:
            index.append(
                {
                    "kind": "recipe",
                    "id": recipe["id"],
                    "sectionId": section["id"],
                    "section": section["name"],
                    "title": recipe["title"],
                    "meta": recipe.get("meta"),
                    "macros": extract_macros(recipe.get("blocks") or []),
                    "rating": recipe.get("rating"),
                    "image": recipe.get("image"),
                    "images": recipe.get("images") or [],
                }
            )

    return {
        "title": title,
        "brand": brand,
        "intro": intro,
        "footer": footer,
        "sections": sections,
        "index": index,
    }


def main() -> None:
    data = parse_markdown(MD_PATH.read_text(encoding="utf-8"))
    OUT_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_sitemap(data)
    write_homepage_json_ld(data)
    n_static = write_static_recipe_pages(data)
    n = len(data["index"])
    print(f"Wrote {OUT_PATH.name}: {len(data['sections'])} sections, {n} index rows")
    print(f"Wrote {SITEMAP_PATH.name}, homepage JSON-LD, {n_static} static pages in r/")
    for s in data["sections"]:
        print(f"  - {s['id']}: {s['name']} ({len(s['recipes'])} recipes)")


def html_escape(value: object) -> str:
    return (
        str(value if value is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def absolute_url(path: str | None) -> str | None:
    if not path:
        return None
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return f"{SITE_URL}/{path.lstrip('./')}"


def block_items(blocks: list[dict], label: str) -> list[str]:
    for block in blocks or []:
        if block.get("label") == label:
            items = list(block.get("items") or [])
            if block.get("content"):
                items.insert(0, block["content"])
            return [str(x).strip() for x in items if str(x).strip()]
    return []


def block_steps(blocks: list[dict]) -> list[str]:
    for block in blocks or []:
        if block.get("label") == "Valmistus":
            steps = [str(s).strip() for s in (block.get("steps") or []) if str(s).strip()]
            if steps:
                return steps
            if block.get("content"):
                return [str(block["content"]).strip()]
            return [str(x).strip() for x in (block.get("items") or []) if str(x).strip()]
    return []


def recipe_description(recipe: dict) -> str:
    parts = []
    if recipe.get("meta"):
        parts.append(str(recipe["meta"]))
    macros = extract_macros(recipe.get("blocks") or [])
    if macros:
        parts.append(macros)
    if not parts:
        parts.append(f"{recipe['title']} — Mikin Reseptikirja")
    text = " · ".join(parts)
    return text if len(text) <= 160 else text[:157].rstrip() + "…"


def recipe_schema(recipe: dict, section_name: str) -> dict:
    ingredients = block_items(recipe.get("blocks") or [], "Ainekset")
    steps = block_steps(recipe.get("blocks") or [])
    images = [absolute_url(p) for p in (recipe.get("images") or []) if absolute_url(p)]
    if not images and recipe.get("image"):
        img = absolute_url(recipe["image"])
        if img:
            images = [img]

    schema: dict = {
        "@type": "Recipe",
        "@id": f"{SITE_URL}/r/{recipe['id']}.html#recipe",
        "name": recipe["title"],
        "url": f"{SITE_URL}/r/{recipe['id']}.html",
        "description": recipe_description(recipe),
        "inLanguage": "fi",
        "recipeCategory": section_name,
        "author": {"@type": "Person", "name": "Mikki"},
        "isPartOf": {"@type": "WebSite", "name": "Mikin Reseptikirja", "url": SITE_URL},
    }
    if images:
        schema["image"] = images if len(images) > 1 else images[0]
    if ingredients:
        schema["recipeIngredient"] = ingredients
    if steps:
        schema["recipeInstructions"] = [
            {"@type": "HowToStep", "position": i + 1, "text": step}
            for i, step in enumerate(steps)
        ]
    return schema


def homepage_graph(data: dict) -> dict:
    elements = []
    for i, row in enumerate(data.get("index") or [], start=1):
        elements.append(
            {
                "@type": "ListItem",
                "position": i,
                "url": f"{SITE_URL}/r/{row['id']}.html",
                "name": row["title"],
            }
        )
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{SITE_URL}/#website",
                "name": "Mikin Reseptikirja",
                "url": f"{SITE_URL}/",
                "inLanguage": "fi",
                "description": (
                    "Proteiinipainotteinen reseptikirja fat loss -tavoitteeseen: "
                    "korkea proteiini, kontrolloidut kalorit, arvosanat ja makrot."
                ),
                "publisher": {"@type": "Person", "name": "Mikki"},
            },
            {
                "@type": "ItemList",
                "@id": f"{SITE_URL}/#recipes",
                "name": "Mikin reseptit",
                "numberOfItems": len(elements),
                "itemListElement": elements,
            },
        ],
    }


def write_homepage_json_ld(data: dict) -> None:
    if not INDEX_HTML_PATH.is_file():
        print("Skip JSON-LD inject: index.html missing")
        return
    html = INDEX_HTML_PATH.read_text(encoding="utf-8")
    start = "<!-- BUILD:JSON-LD -->"
    end = "<!-- /BUILD:JSON-LD -->"
    if start not in html or end not in html:
        print("Skip JSON-LD inject: markers missing in index.html")
        return
    payload = json.dumps(homepage_graph(data), ensure_ascii=False, indent=2)
    block = (
        f"{start}\n"
        f'    <script type="application/ld+json">\n{payload}\n    </script>\n'
        f"    {end}"
    )
    before, rest = html.split(start, 1)
    _, after = rest.split(end, 1)
    INDEX_HTML_PATH.write_text(before + block + after, encoding="utf-8")


def write_sitemap(data: dict) -> None:
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [
        (f"{SITE_URL}/", "1.0", "weekly"),
        (f"{SITE_URL}/reseptikirja.md", "0.9", "weekly"),
        (f"{SITE_URL}/recipes.json", "0.8", "weekly"),
        (f"{SITE_URL}/llms.txt", "0.7", "monthly"),
        (f"{SITE_URL}/AGENTS.md", "0.5", "monthly"),
        (f"{SITE_URL}/r/", "0.8", "weekly"),
    ]
    # Only canonical static recipe URLs — SPA ?r= duplicates stay out of the sitemap.
    for row in data.get("index") or []:
        urls.append((f"{SITE_URL}/r/{row['id']}.html", "0.8", "weekly"))

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, priority, changefreq in urls:
        lines.extend(
            [
                "  <url>",
                f"    <loc>{html_escape(loc)}</loc>",
                f"    <lastmod>{now}</lastmod>",
                f"    <changefreq>{changefreq}</changefreq>",
                f"    <priority>{priority}</priority>",
                "  </url>",
            ]
        )
    lines.append("</urlset>")
    lines.append("")
    SITEMAP_PATH.write_text("\n".join(lines), encoding="utf-8")


def render_static_blocks(blocks: list[dict]) -> str:
    parts: list[str] = []
    for block in blocks or []:
        label = block.get("label") or ""
        parts.append(f"<h2>{html_escape(label)}</h2>")
        if block.get("content"):
            parts.append(f"<p>{html_escape(block['content'])}</p>")
        items = block.get("items") or []
        steps = block.get("steps") or []
        if items:
            parts.append("<ul>")
            for item in items:
                parts.append(f"<li>{html_escape(item)}</li>")
            parts.append("</ul>")
        if steps:
            parts.append("<ol>")
            for step in steps:
                text = step.get("text") if isinstance(step, dict) else step
                parts.append(f"<li>{html_escape(text)}</li>")
            parts.append("</ol>")
    return "\n".join(parts)


def write_static_recipe_pages(data: dict) -> int:
    STATIC_RECIPE_DIR.mkdir(exist_ok=True)
    keep: set[str] = {"index.html"}
    count = 0

    listing_rows = []
    for section in data.get("sections") or []:
        for recipe in section.get("recipes") or []:
            rid = recipe["id"]
            keep.add(f"{rid}.html")
            page_url = f"{SITE_URL}/r/{rid}.html"
            spa_url = f"{SITE_URL}/?r={rid}"
            desc = recipe_description(recipe)
            image = absolute_url(recipe.get("image")) or DEFAULT_OG_IMAGE
            schema = {
                "@context": "https://schema.org",
                "@graph": [
                    recipe_schema(recipe, section["name"]),
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {
                                "@type": "ListItem",
                                "position": 1,
                                "name": "Mikin Reseptikirja",
                                "item": f"{SITE_URL}/",
                            },
                            {
                                "@type": "ListItem",
                                "position": 2,
                                "name": section["name"],
                                "item": f"{SITE_URL}/r/",
                            },
                            {
                                "@type": "ListItem",
                                "position": 3,
                                "name": recipe["title"],
                                "item": page_url,
                            },
                        ],
                    },
                ],
            }
            meta_bits = []
            if isinstance(recipe.get("rating"), int):
                meta_bits.append(f"Arvosana {recipe['rating']}/10")
            if recipe.get("meta"):
                meta_bits.append(html_escape(recipe["meta"]))
            rating_html = (
                f'<p class="meta">{" · ".join(meta_bits)}</p>' if meta_bits else ""
            )
            img_html = (
                f'<p><img src="{html_escape("../" + recipe["image"])}" alt="{html_escape(recipe["title"])}" width="800" loading="lazy" /></p>'
                if recipe.get("image")
                else ""
            )
            html = f"""<!DOCTYPE html>
<html lang="fi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html_escape(recipe["title"])} — Mikin Reseptikirja</title>
  <meta name="description" content="{html_escape(desc)}" />
  <meta name="robots" content="index,follow" />
  <link rel="canonical" href="{html_escape(page_url)}" />
  <link rel="icon" href="../favicon.svg" type="image/svg+xml" />
  <meta property="og:type" content="article" />
  <meta property="og:locale" content="fi_FI" />
  <meta property="og:site_name" content="Mikin Reseptikirja" />
  <meta property="og:url" content="{html_escape(page_url)}" />
  <meta property="og:title" content="{html_escape(recipe["title"])} — Mikin Reseptikirja" />
  <meta property="og:description" content="{html_escape(desc)}" />
  <meta property="og:image" content="{html_escape(image)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html_escape(recipe["title"])} — Mikin Reseptikirja" />
  <meta name="twitter:description" content="{html_escape(desc)}" />
  <meta name="twitter:image" content="{html_escape(image)}" />
  <script type="application/ld+json">
{json.dumps(schema, ensure_ascii=False, indent=2)}
  </script>
  <style>
    body {{ font-family: Georgia, "Times New Roman", serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; color: #1a1a1a; }}
    a {{ color: inherit; }}
    .meta {{ color: #555; }}
    img {{ max-width: 100%; height: auto; }}
    nav {{ margin-bottom: 1.5rem; font-family: system-ui, sans-serif; font-size: 0.95rem; }}
  </style>
</head>
<body>
  <nav>
    <a href="../">Mikin Reseptikirja</a> ·
    <a href="./">{html_escape(section["name"])}</a> ·
    <a href="{html_escape(spa_url)}">Interaktiivinen näkymä</a>
  </nav>
  <article>
    <h1>{html_escape(recipe["title"])}</h1>
    {rating_html}
    {img_html}
    {render_static_blocks(recipe.get("blocks") or [])}
  </article>
</body>
</html>
"""
            (STATIC_RECIPE_DIR / f"{rid}.html").write_text(html, encoding="utf-8")
            listing_rows.append(
                f'<li><a href="./{html_escape(rid)}.html">{html_escape(recipe["title"])}</a>'
                f' <span class="meta">({html_escape(section["name"])})</span></li>'
            )
            count += 1

    listing = f"""<!DOCTYPE html>
<html lang="fi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Reseptit — Mikin Reseptikirja</title>
  <meta name="description" content="Staattinen listaus Mikin Reseptikirjan resepteistä hakukoneille ja agenteille." />
  <link rel="canonical" href="{SITE_URL}/r/" />
  <link rel="icon" href="../favicon.svg" type="image/svg+xml" />
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; }}
    .meta {{ color: #555; }}
  </style>
</head>
<body>
  <p><a href="../">← Mikin Reseptikirja</a></p>
  <h1>Reseptit</h1>
  <p>Staattiset reseptisivut (indeksoitava HTML). Interaktiivinen hakemisto: <a href="../">etusivu</a>.</p>
  <ul>
    {"".join(listing_rows)}
  </ul>
</body>
</html>
"""
    (STATIC_RECIPE_DIR / "index.html").write_text(listing, encoding="utf-8")

    for path in STATIC_RECIPE_DIR.glob("*.html"):
        if path.name not in keep:
            path.unlink()

    return count


if __name__ == "__main__":
    main()

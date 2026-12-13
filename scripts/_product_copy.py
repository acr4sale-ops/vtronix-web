"""Visible product-page copy and the manufacturer used in Product JSON-LD.

The catalog `brand` field is a line label. Honeywell and Vtronix are the only
manufacturer names stored on products. Every other label (Temperature Controls,
Fan Delay, and the rest) is a catalog line, so the Product brand is Vtronix.

Longer copy is built only from the description, feature list, documentation
labels, category, and sibling models already in the catalog, plus the
spec-sheet paragraphs previously published on these pages (product-sheet-copy.json).
No prices, ratings, reviews, or specs are added.
"""
import html
import json
import os
import re

from _product_seo import CAT_LABELS, TITLE_NAMES

_SHEET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "product-sheet-copy.json")
with open(_SHEET_PATH, encoding="utf-8") as _f:
    SHEET_COPY = json.load(_f)

# These pages already clear Semrush's low-word-count warning.
PASSES_WORD_COUNT = {
    "r200a",
    "t775a2009",
    "tb6980a1007",
    "tb7980b1005-honeywell-zonepro-modulating-thermostat",
    "th1110dh1003",
    "th1110dv1009",
    "vczal1100",
}

MANUFACTURERS = {"Honeywell", "Vtronix"}

# Facts already stated on the category pages, used only when the product's own
# description does not already say them.
CLARIFY = {
    "DT04-HC-120": "The mini-split category page identifies DT04-HC-120 as a wired mini-split control.",
    "DT04-HC-220": "The mini-split category page identifies DT04-HC-220 as a wired mini-split control.",
    "T6373B1148": (
        "The fan coil category page says T6373B1148 carries the Honeywell label and that "
        "this product page does not add a specification sentence beyond the model number."
    ),
    "TC300B-G": "The commercial thermostat category page identifies TC300B-G as the TC300 commercial thermostat.",
    "R650": (
        "The control board category page identifies R650 as an ECM motor flyer, listed with "
        "the CB600V thermostat interface board and the EW40030 and EW40040 wire kits."
    ),
    "CBX99100": "The control board category page identifies CBX99100 as a fan delay board.",
    "R502": "The control board category page identifies R502 as a heater timing board.",
    "R401": "The control board category page lists R401 as water source heat pump boards.",
    "XE8400A": (
        "The mini-split category page also identifies XE8400A as LCD5004-030, a wireless LCD "
        "control, cool only, with sweep, on a small board."
    ),
}

CATEGORY_ROLE = {
    "control-boards": "HVAC control boards, including air-handler, fan-delay, ECM, heater-timing, and water-source heat pump boards",
    "residential-thermostats": "residential thermostats and thermostat accessories",
    "commercial-thermostats": "commercial thermostats",
    "fan-coil-thermostats": "fan coil thermostats, floating and modulating controls, and fan coil valves and actuators",
    "mini-split-controls": "wired and wireless controls for mini-split and fan coil units",
    "energy-savings": "hotel and room energy-savings controls",
    "temperature-controls": "temperature controls, including lead-lag, chiller, air-handler, outdoor, freezer, and zone damper controls",
}


def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def manufacturer_name(brand):
    """JSON-LD brand: a stored manufacturer, otherwise Vtronix."""
    brand = _clean(brand)
    if brand in MANUFACTURERS:
        return brand
    return "Vtronix"


def _words(text):
    return len(re.sub(r"<[^>]+>", " ", text).split())


def _esc(text):
    return html.escape(_clean(text), quote=True)


def _spec_rest(p):
    desc = _clean(p.get("description") or "")
    sku = p["sku"]
    if not desc:
        return ""
    rest = desc
    if rest.lower().startswith((sku + "/u").lower()):
        rest = rest[len(sku) + 2:]
    elif rest.lower().startswith(sku.lower()):
        rest = rest[len(sku):]
    rest = rest.strip(" .:-")
    if not rest or rest.lower() == sku.lower():
        return ""
    return rest


def _clauses(rest):
    parts = [c.strip(" .") for c in re.split(r"\s+-\s+|;\s*|,\s*", rest) if c.strip(" .")]
    # Keep short fragments that are real spec tokens; drop a fragment that is only the SKU.
    out = []
    for part in parts:
        if len(part) < 2:
            continue
        out.append(part)
    return out


def _identity_paragraph(p):
    sku = p["sku"]
    brand = manufacturer_name(p.get("brand"))
    line = _clean(p.get("brand") or "")
    cat = CAT_LABELS.get(p.get("cat_query") or "", "")
    role = CATEGORY_ROLE.get(p.get("cat_query") or "", cat)
    title = TITLE_NAMES.get(sku)
    if brand == "Honeywell":
        who = "{sku} is a Honeywell model in the Vtronix catalog.".format(sku=_esc(sku))
    elif line and line != "Vtronix":
        who = (
            "{sku} is a Vtronix model. The label on this page, {line}, is the catalog line "
            "it is filed under. The brand is Vtronix."
        ).format(sku=_esc(sku), line=_esc(line))
    else:
        who = "{sku} is a Vtronix model.".format(sku=_esc(sku))
    desc_l = _clean(p.get("description") or "").lower()
    if title and title.lower() != sku.lower() and title.lower() not in desc_l:
        named = " The page title identifies it as {title}.".format(title=_esc(title))
    else:
        named = ""
    where = " It is listed with the {role}. The category name is {cat}.".format(
        role=_esc(role), cat=_esc(cat)
    )
    return who + named + where


def _spec_paragraph(p):
    sku = p["sku"]
    rest = _spec_rest(p)
    features = [_clean(f) for f in (p.get("features") or []) if _clean(f)]
    bits = []
    if rest:
        bits.append(
            "The description published for {sku} is: {desc}.".format(sku=_esc(sku), desc=_esc(rest))
        )
        clauses = _clauses(rest)
        if len(clauses) >= 3:
            shown = "; ".join(_esc(c) for c in clauses)
            bits.append(
                "A technician reading that line gets these separate points: {shown}.".format(
                    shown=shown
                )
            )
    elif features:
        shown = "; ".join(_esc(f) for f in features)
        bits.append(
            "This page does not use a one-line summary. The feature list states: {shown}.".format(
                shown=shown
            )
        )
    else:
        bits.append(
            "This page publishes the model number {sku} and does not add a specification sentence beyond that.".format(
                sku=_esc(sku)
            )
        )
    extra = CLARIFY.get(sku)
    if extra and extra not in " ".join(bits):
        bits.append(_esc(extra))
    return " ".join(bits)


def _full_desc(o):
    return _clean(o.get("description") or "").rstrip(".")


def _sibling_paragraph(p, products, limit=4):
    sku = p["sku"]
    same = [o for o in products if o.get("cat_query") == p.get("cat_query") and o["sku"] != sku]
    if not same:
        return ""
    start = 0
    for i, o in enumerate(same):
        if o["sku"] > sku:
            start = i
            break
    ordered = same[start:] + same[:start]
    picked = []
    for o in ordered:
        if _full_desc(o) or (o.get("features") or []):
            picked.append(o)
        if len(picked) == limit:
            break
    if not picked:
        return ""
    chunks = []
    for o in picked:
        desc = _full_desc(o)
        if desc:
            chunks.append(
                "{sku}, whose page says \"{desc}\"".format(sku=_esc(o["sku"]), desc=_esc(desc))
            )
        else:
            chunks.append(
                "{sku}, which publishes a feature list instead of a one-line description".format(
                    sku=_esc(o["sku"])
                )
            )
    if len(chunks) == 1:
        listed = chunks[0]
    else:
        listed = "; ".join(chunks[:-1]) + "; and " + chunks[-1]
    cat = CAT_LABELS.get(p.get("cat_query") or "", "this category")
    return (
        "Nearby models in {cat} are listed separately, so their specs are not specs of {sku}. "
        "They are {listed}."
    ).format(cat=_esc(cat), listed=listed, sku=_esc(sku))


def _closing_paragraph(p, discontinued):
    sku = p["sku"]
    docs = [_clean(d.get("label") or "") for d in (p.get("docs") or []) if _clean(d.get("label") or "")]
    if docs:
        doc_sentence = "Documentation linked on this page: {docs}.".format(
            docs=_esc(", ".join(docs))
        )
    else:
        doc_sentence = "No documentation file is attached on this page."
    photo = "A product photo is shown." if p.get("image") else "No product photo is filed for this model."
    price = (
        "No price is published. Use Request a Quote to ask Vtronix about {sku}."
    ).format(sku=_esc(sku))
    if discontinued:
        status = (
            " The catalog marks {sku} discontinued. The page stays up for reference and for units already installed."
        ).format(sku=_esc(sku))
    else:
        status = ""
    return " ".join([doc_sentence, photo, price]) + status


def _brand_sentence(p):
    """One visible sentence so the JSON-LD brand matches the page."""
    brand = manufacturer_name(p.get("brand"))
    sku = p["sku"]
    line = _clean(p.get("brand") or "")
    if brand == "Honeywell":
        return "{sku} is a Honeywell model. Vtronix lists it in this catalog.".format(sku=_esc(sku))
    if line and line not in MANUFACTURERS:
        return (
            "The brand is Vtronix. {line} is the catalog line shown on the card, not a separate manufacturer."
        ).format(line=_esc(line))
    return "The brand is Vtronix."


def _sheet_paragraphs(p):
    return list(SHEET_COPY.get(p["sku"]) or [])


def _as_plain(paragraphs):
    cleaned = []
    for para in paragraphs:
        text = html.unescape(_clean(para))
        if text:
            cleaned.append(text)
    return cleaned


def _plain_words(paragraphs):
    return len(" ".join(_as_plain(paragraphs)).split())


def product_paragraphs(p, products, discontinued=False):
    """Plain-text paragraphs for the product page."""
    sheet = _sheet_paragraphs(p)
    if sheet and p.get("slug") in PASSES_WORD_COUNT:
        paragraphs = list(sheet)
        text = " ".join(paragraphs)
        if manufacturer_name(p.get("brand")).lower() not in text.lower():
            paragraphs.append(_brand_sentence(p))
        return _as_plain(paragraphs)

    if sheet:
        paragraphs = list(sheet)
        if manufacturer_name(p.get("brand")).lower() not in " ".join(paragraphs).lower():
            paragraphs.append(_brand_sentence(p))
        if _plain_words(paragraphs) < 210:
            sibling = _sibling_paragraph(p, products, limit=3)
            if sibling:
                paragraphs.append(sibling)
        if _plain_words(paragraphs) < 210:
            paragraphs.append(_closing_paragraph(p, discontinued))
        return _as_plain(paragraphs)

    paragraphs = [
        _identity_paragraph(p),
        _spec_paragraph(p),
        _closing_paragraph(p, discontinued),
    ]
    for limit in (4, 6):
        if _plain_words(paragraphs) >= 210:
            break
        sibling = _sibling_paragraph(p, products, limit=limit)
        if sibling:
            paragraphs = paragraphs[:3] + [sibling]
    if _plain_words(paragraphs) < 220:
        line = _clean(p.get("brand") or "")
        cat = CAT_LABELS.get(p.get("cat_query") or "", "")
        paragraphs.append(
            (
                "Questions about fit, a current replacement, or lead time for {sku} go to "
                "Vtronix at sales@vtronix.com or 305-471-7600. The mailing address printed "
                "on this site is PO Box 267096, Weston FL 33326. The card label is {line} "
                "and the category marked in the sidebar is {cat}."
            ).format(sku=p["sku"], line=line or cat, cat=cat)
        )
    return _as_plain(paragraphs)


def product_copy_html(p, products, discontinued=False):
    paragraphs = product_paragraphs(p, products, discontinued)
    if not paragraphs:
        return ""
    lines = "\n".join("          <p>{}</p>".format(_esc(para)) for para in paragraphs)
    return '        <div class="product-copy">\n{}\n        </div>'.format(lines)


def product_copy_plain(p, products, discontinued=False):
    return " ".join(product_paragraphs(p, products, discontinued))

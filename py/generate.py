"""Build the individual cards and TTS sheets together, without clearing existing art."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "Cards"
RESOURCES = ROOT / "resources"
CELL = (384, 512)
# Insertion order is part of the workshop CardID mapping.
BASIC = {
    "UK": ({"BA": 5, "LB": 4, "BN": 5, "SB": 5}, {"BN": 1, "AP": 4}),
    "US": ({"BA": 5, "LB": 4, "BN": 5, "SB": 4}, {"AP": 6}),
    "USSR": ({"BA": 8, "LB": 6, "BN": 1, "SB": 2}, {"BA": 1, "LB": 1, "AP": 3}),
    "GR": ({"BA": 6, "LB": 7, "BN": 2, "SB": 2}, {"LB": 1, "AP": 5}),
    "ITA": ({"BA": 4, "LB": 4, "BN": 3, "SB": 2}, {"LB": 1, "BN": 1, "AP": 3}),
    "JP": ({"BA": 4, "LB": 3, "BN": 6, "SB": 4}, {"BN": 1, "AP": 5}),
}
DECK_SIZES = {"UK": (37, 29), "US": (39, 33), "USSR": (34, 24),
              "GR": (41, 27), "ITA": (30, 24), "JP": (34, 28)}


@lru_cache(maxsize=32)
def font(size, bold=False):
    return ImageFont.truetype(str(RESOURCES / ("msyhbd.ttc" if bold else "msyh.ttc")), size)


def wrap(text, face, width):
    """Keep Chinese punctuation and closing brackets off the start of a line."""
    lines = []
    while text:
        n = min(len(text), 32)
        while n and face.getlength(text[:n]) > width:
            n -= 1
        if 0 < len(text) - n < 5:
            n = len(text) - 5
        while n > 1 and n < len(text) and (
            text[n] in "，。：；、！？）>】》" or text[n - 1] in "（<【《"
            or (text[n].isascii() and text[n].isalnum()
                and text[n - 1].isascii() and text[n - 1].isalnum())
        ):
            n -= 1
        for left, right in (("<", ">"), ("【", "】")):
            start = text.rfind(left, 0, n)
            if start > 0 and right not in text[start:n] and right in text[n:]:
                n = start
        if not n:
            raise ValueError(text)
        lines.append(text[:n])
        text = text[n:]
    return lines


def draw_card(country, kind, scale, card=None):
    suffix = "_" + card["cn_fr"] if card and card.get("cn_fr") else ""
    with Image.open(CARDS / "template" / f"{kind}_{country}{suffix}.png") as template:
        image = template.resize(tuple(d * scale for d in CELL), Image.Resampling.BILINEAR)
    if not card:
        return image

    draw = ImageDraw.Draw(image)
    title, sub = card["title"], card.get("sub_text", "")
    width = 329 * scale
    for size in range(21, 14, -1):
        heading = font(size * scale, True)
        if heading.getlength(title) <= width:
            break
    else:
        raise ValueError(f"Title too wide: {title}")
    draw.text((30 * scale, 344 * scale), title, font=heading, fill="black", anchor="lt")
    bottom = 487 * scale
    if sub:
        caption = font(17 * scale)
        draw.text((359 * scale, bottom), sub, font=caption, fill="#777777", anchor="rb")
        bottom -= 21 * scale
    top = 370 * scale
    for size in range(19, 13, -1):
        body = font(size * scale)
        lines = wrap(card["text"], body, width)
        step = (size + 3) * scale
        if all(top + i * step + body.getbbox(line, anchor="lt")[3] <= bottom
               for i, line in enumerate(lines)):
            break
    else:
        raise ValueError(f"Text overflows: {title}")
    for i, line in enumerate(lines):
        draw.text((30 * scale, top + i * step), line, font=body, fill="black", anchor="lt")
    return image


def read_cards(country):
    path = ROOT / "text" / f"cards_{country}.json"
    cards = json.loads(path.read_text(encoding="utf-8-sig"))
    result = []
    titles = set()
    for card in cards:
        # The draft TV pack contains unnamed placeholders and has no TTS deck.
        if card.get("substituted") or card["dlc"] == "tv":
            continue
        title = card["title"]
        if (card["country"] != country or card["dlc"] not in ("base", "am/ah")
                or not title or not card["text"] or title.casefold() in titles
                or any(ch in title for ch in '<>:"/\\|?*')):
            raise ValueError(f"Invalid card in {path}: {card}")
        titles.add(title.casefold())
        result.append(card)
    return result


def generate(country, cards, output):
    single = output / "Individual" / country
    for folder in ("basic", "special"):
        (single / folder).mkdir(parents=True, exist_ok=True)
    base, extra = BASIC[country]
    for kind, count in (Counter(base) + Counter(extra)).items():
        draw_card(country, kind, 2).save(single / "basic" / f"[{count}]{kind}.png")

    with Image.open(RESOURCES / f"QMG_back_{country}.png") as src:
        back = src.resize(CELL, Image.Resampling.BILINEAR)
    for index, (dlc, name, counts) in enumerate((("base", "base", base), ("am/ah", "amah", extra))):
        faces = []
        for kind, count in counts.items():
            faces.extend([draw_card(country, kind, 1)] * count)
        for card in cards:
            if card["dlc"] == dlc:
                draw_card(country, card["type"], 2, card).save(single / "special" / (card["title"] + ".png"))
                faces.append(draw_card(country, card["type"], 1, card))
        if len(faces) != DECK_SIZES[country][index] or len(faces) > 69:
            raise ValueError(f"Unexpected TTS deck size: {country} {name} {len(faces)}")
        sheet = Image.new(faces[0].mode, (CELL[0] * 10, CELL[1] * 7))
        for i, face in enumerate(faces):
            sheet.paste(face, (i % 10 * CELL[0], i // 10 * CELL[1]))
        sheet.paste(back, (9 * CELL[0], 6 * CELL[1]))
        sheet.save(output / f"QMG_cards_{country}_{name}.png")
        print(country, name, len(faces), flush=True)


def publish(src, dest):
    # Windows retains the private temp directory ACL on renamed files. Create
    # the final copy next to its destination so it inherits the normal ACL.
    dest.parent.mkdir(parents=True, exist_ok=True)
    sibling = dest.with_name(f".{uuid4().hex}.tmp")
    try:
        shutil.copyfile(src, sibling)
        sibling.replace(dest)
    finally:
        sibling.unlink(missing_ok=True)


def main():
    cards = {country: read_cards(country) for country in BASIC}
    # Publish only after all countries render. Preserve unrelated files and drafts.
    with TemporaryDirectory(dir=CARDS, prefix=".build-") as tmp:
        output = Path(tmp)
        for country, data in cards.items():
            generate(country, data, output)
        for src in output.rglob("*.png"):
            publish(src, CARDS / src.relative_to(output))


if __name__ == "__main__":
    main()

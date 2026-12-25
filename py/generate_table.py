"""Generate the Chinese tabletop UI and counters using the mod's board template."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "resources"


def font(size):
    return ImageFont.truetype(str(RES / "msyhbd.ttc"), size)


def panel(draw, bounds, title, rows):
    left, top, right, bottom = bounds
    mid = (left + right) // 2
    ink, paper, trim = "#212d38", "#faefd5", "#ad8147"
    draw.rectangle(bounds, fill=paper, outline=ink, width=4)
    draw.rectangle((left + 5, top + 5, right - 5, top + 45), fill=ink)
    draw.text((mid, top + 23), title, fill=paper, font=font(25), anchor="mm")
    draw.line((left + 5, top + 46, right - 5, top + 46), fill=trim, width=3)
    step = (bottom - top - 55) / len(rows)
    for i, row in enumerate(rows):
        y = top + 50 + (i + 0.5) * step
        draw.text((mid, y), row, fill=ink, font=font(22), anchor="mm")


def board():
    # Keep the original art separate so rerunning the build never layers labels.
    with Image.open(RES / "map" / "board-background.png") as template:
        if template.size != (3366, 1803):
            raise ValueError("Unexpected map template dimensions")
        surface = template.convert("RGBA")
    draw = ImageDraw.Draw(surface)
    panel(draw, (520, 1480, 765, 1690), "每轮行动顺序",
          ["1　德国　　2　英国", "3　日本　　4　苏联", "5　意大利　6　美国"])
    panel(draw, (2974, 1475, 3224, 1690), "每国回合流程",
          ["1　出牌　　2　空军", "3　补给　　4　计分", "5　弃牌　　6　摸牌"])
    panel(draw, (3092, 588, 3256, 725), "美国　→", ["与另一侧", "为同一地区"])
    surface.save(ROOT / "QMG_Worldmap.png")


def marker(name, label, detail, color):
    icon = Image.new("RGBA", (320, 320))
    draw = ImageDraw.Draw(icon)
    draw.ellipse((1, 1, 318, 318), fill=color, outline="#171e26", width=10)
    draw.ellipse((17, 17, 302, 302), outline="#f2cb80", width=5)
    draw.text((160, 121), label, anchor="mm", font=font(75), fill="white")
    draw.line((68, 172, 252, 172), fill="#f2cb80", width=4)
    draw.text((160, 213), detail, anchor="mm", font=font(43), fill="#fff0d6")
    icon.resize((256, 256), Image.Resampling.LANCZOS).save(ROOT / "Tokens" / f"QMG_{name}.png")


if __name__ == "__main__":
    board()
    marker("Home_FR", "法国", "大本营", "#16436b")
    marker("Home_CN", "中国", "大本营", "#963630")
    marker("Scorched", "焦土", "轴心无星", "#56281e")
    marker("Relocated", "迁都", "取消星号", "#343948")

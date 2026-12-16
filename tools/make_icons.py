"""Render the flyer's SVG icons as PNGs, because Gmail and Outlook do not display SVG.

Run once after changing a colour:  pip install cairosvg && python3 tools/make_icons.py
Output goes to assets/ (2x resolution; the email shows them at half size).
"""
import pathlib
import cairosvg

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets"
BLUE = "#1d5bd8"

# Icon paths copied from the designer's HTML (24x24 viewBox, white stroke).
ICONS = {
    "icon-calendar": '<rect height="15" rx="2.5" width="17" x="3.5" y="5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    "icon-clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "icon-pin": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0114 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
}

# Agenda timeline dots: coloured ring, white ring, coloured centre (as in the flyer).
DOTS = {"dot-green": "#1aa84a", "dot-blue": "#1d5bd8", "dot-purple": "#7b2fd0"}


def icon_svg(paths: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">'
        f'<circle cx="48" cy="48" r="48" fill="{BLUE}"/>'
        '<g transform="translate(24.7 24.7) scale(1.94)" fill="none" stroke="#fff" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{paths}</g></svg>'
    )


def dot_svg(color: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">'
        f'<circle cx="24" cy="24" r="24" fill="{color}"/>'
        '<circle cx="24" cy="24" r="19" fill="#fff"/>'
        f'<circle cx="24" cy="24" r="12" fill="{color}"/></svg>'
    )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, paths in ICONS.items():
        cairosvg.svg2png(bytestring=icon_svg(paths).encode(), write_to=str(OUT / f"{name}.png"))
    for name, color in DOTS.items():
        cairosvg.svg2png(bytestring=dot_svg(color).encode(), write_to=str(OUT / f"{name}.png"))
    print("icons written to", OUT)

"""Deterministic procedural ASCII and SVG mugshots for Git suspects."""

from __future__ import annotations

import hashlib
import html
from typing import List

from .models import SuspectProfile

ASCII_HATS = [
    "   .-------.   ",
    "  /  _____  \\  ",
    "  .-'-----'-.  ",
    "   /\\_/\\_/\\    ",
    "  [=========]  ",
    "   ~ ~ ~ ~ ~   ",
]

ASCII_EYES = [
    " |  o     o  | ",
    " |  O     O  | ",
    " | [o]---[o] | ",
    " |  -     -  | ",
    " |  @     @  | ",
    " |  >     <  | ",
    " |  •     •  | ",
]

ASCII_MOUTHS = [
    " |    ___    | ",
    " |   /   \\   | ",
    " |   \\___/   | ",
    " |   ~~~~~   | ",
    " |    ---    | ",
    " |   [===]   | ",
]

SVG_SKIN_TONES = ["#f4d1ae", "#e8b48a", "#d2996c", "#a96e44", "#7b4b2a", "#f7dfc4"]
SVG_HAIR_COLORS = ["#1e1b2e", "#4a2c2a", "#8d5524", "#c9973e", "#5b6270", "#9e2a2b", "#2a4d69"]
SVG_SHIRT_COLORS = ["#e63946", "#457b9d", "#2a9d8f", "#e9c46a", "#8338ec", "#ff6b35", "#3d5a80"]


def _seed_bytes(suspect: SuspectProfile) -> bytes:
    key = f"{suspect.display_name}|{suspect.email}|{suspect.archetype}".encode("utf-8")
    return hashlib.sha256(key).digest()


def render_ascii_mugshot(suspect: SuspectProfile) -> List[str]:
    """Generate a compact framed ASCII booking mugshot for a suspect."""
    b = _seed_bytes(suspect)
    hat = ASCII_HATS[b[0] % len(ASCII_HATS)]
    # Give night owls bloodshot/wide eyes and arsonists intense eyes
    if suspect.archetype_badge == "NIGHT OWL":
        eyes = " | (@)   (@) | "
    elif suspect.archetype_badge == "YOLO DEPLOYER":
        eyes = " | [■]---[■] | "
    else:
        eyes = ASCII_EYES[b[1] % len(ASCII_EYES)]
    mouth = ASCII_MOUTHS[b[2] % len(ASCII_MOUTHS)]

    placard = f"{suspect.suspect_id} {suspect.archetype_badge}"[:19].center(19)
    return [
        "+---------------------+",
        "| 6'0\"  ...........   |",
        f"| 5'9\" {hat}|",
        f"| 5'6\" {eyes}|",
        f"| 5'3\" {mouth}|",
        "| 5'0\"  \\_______/     |",
        "|   +-------------+   |",
        f"|  [{placard}]|",
        "+---------------------+",
    ]


def render_svg_mugshot(suspect: SuspectProfile) -> str:
    """Generate an inline SVG police-lineup mugshot portrait for the HTML Case File."""
    b = _seed_bytes(suspect)
    skin = SVG_SKIN_TONES[b[0] % len(SVG_SKIN_TONES)]
    hair = SVG_HAIR_COLORS[b[1] % len(SVG_HAIR_COLORS)]
    shirt = SVG_SHIRT_COLORS[b[2] % len(SVG_SHIRT_COLORS)]
    has_glasses = (b[3] % 2 == 0) or suspect.archetype_badge in ("NIGHT OWL", "BUS FACTOR RISK")
    has_eyebags = suspect.night_commits >= 1 or suspect.archetype_badge == "NIGHT OWL"
    has_beanie = b[4] % 3 == 0
    is_shouting = suspect.archetype_badge in ("HOTFIX HERO", "YOLO DEPLOYER")
    placard_id = html.escape(suspect.suspect_id)
    placard_badge = html.escape(suspect.archetype_badge[:14])

    hair_svg = (
        f'<path d="M44 58 C44 26, 116 26, 116 58 Z" fill="{shirt}" stroke="#0f111a" stroke-width="2.5"/>'
        f'<rect x="42" y="52" width="76" height="10" rx="5" fill="#1b1f33" stroke="#0f111a" stroke-width="2"/>'
        if has_beanie
        else f'<path d="M46 62 C44 28, 116 28, 114 62 C108 48, 92 44, 80 46 C66 44, 52 48, 46 62 Z" fill="{hair}"/>'
    )

    eyebags_svg = (
        '<path d="M58 84 Q66 89 74 84" fill="none" stroke="#6c5ce7" stroke-width="2" opacity="0.65"/>'
        '<path d="M86 84 Q94 89 102 84" fill="none" stroke="#6c5ce7" stroke-width="2" opacity="0.65"/>'
        if has_eyebags
        else ""
    )

    glasses_svg = (
        '<rect x="55" y="69" width="22" height="14" rx="4" fill="rgba(255,255,255,0.12)" stroke="#11131e" stroke-width="2.5"/>'
        '<rect x="83" y="69" width="22" height="14" rx="4" fill="rgba(255,255,255,0.12)" stroke="#11131e" stroke-width="2.5"/>'
        '<line x1="77" y1="75" x2="83" y2="75" stroke="#11131e" stroke-width="2.5"/>'
        if has_glasses
        else ""
    )

    mouth_svg = (
        '<ellipse cx="80" cy="100" rx="10" ry="6" fill="#2b1218" stroke="#11131e" stroke-width="2"/>'
        if is_shouting
        else '<path d="M68 98 Q80 105 92 97" fill="none" stroke="#1b141a" stroke-width="3" stroke-linecap="round"/>'
    )

    return (
        '<svg viewBox="0 0 160 180" width="140" height="158" role="img" '
        f'aria-label="Mugshot of {html.escape(suspect.display_name)}" '
        'xmlns="http://www.w3.org/2000/svg">'
        '<rect width="160" height="180" rx="10" fill="#181b26"/>'
        '<g stroke="#2c3248" stroke-width="1" opacity="0.85">'
        '<line x1="0" y1="28" x2="160" y2="28"/>'
        '<line x1="0" y1="54" x2="160" y2="54"/>'
        '<line x1="0" y1="80" x2="160" y2="80"/>'
        '<line x1="0" y1="106" x2="160" y2="106"/>'
        '<line x1="0" y1="132" x2="160" y2="132"/>'
        "</g>"
        '<g fill="#6c7699" font-family="monospace" font-size="8">'
        '<text x="6" y="25">6\'0"</text>'
        '<text x="6" y="51">5\'9"</text>'
        '<text x="6" y="77">5\'6"</text>'
        '<text x="6" y="103">5\'3"</text>'
        "</g>"
        f'<path d="M30 160 C34 128, 52 120, 80 120 C108 120, 126 128, 130 160 Z" fill="{shirt}"/>'
        '<rect x="70" y="108" width="20" height="18" rx="6" fill="#000000" opacity="0.18"/>'
        f'<rect x="71" y="106" width="18" height="18" rx="6" fill="{skin}"/>'
        f'<circle cx="48" cy="79" r="7" fill="{skin}"/>'
        f'<circle cx="112" cy="79" r="7" fill="{skin}"/>'
        f'<rect x="50" y="42" width="60" height="72" rx="28" fill="{skin}" stroke="#0f111a" stroke-width="2"/>'
        f"{hair_svg}"
        '<circle cx="66" cy="76" r="4" fill="#0f111a"/>'
        '<circle cx="94" cy="76" r="4" fill="#0f111a"/>'
        '<circle cx="67.2" cy="74.8" r="1.2" fill="#ffffff"/>'
        '<circle cx="95.2" cy="74.8" r="1.2" fill="#ffffff"/>'
        f"{eyebags_svg}"
        f"{glasses_svg}"
        f"{mouth_svg}"
        '<rect x="20" y="138" width="120" height="34" rx="4" fill="#0c0e15" stroke="#eab308" stroke-width="1.5"/>'
        f'<text x="80" y="152" text-anchor="middle" fill="#eab308" font-family="monospace" font-size="10" font-weight="bold">{placard_id}</text>'
        f'<text x="80" y="165" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="8.5">{placard_badge}</text>'
        "</svg>"
    )

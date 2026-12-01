"""Prosedürel SVG görselleri — karakter portreleri (harici görsel gerekmez)."""
from __future__ import annotations

import html
import hashlib

from fastapi import APIRouter, Query, Response

router = APIRouter(prefix="/api/art", tags=["art"])

EXPRESSION_EYES = {
    "nötr": ("circle", 20),
    "sinirli": ("line", 0),
    "şaşkın": ("circle", 34),
    "sinsi": ("line", 14),
}


@router.get("/portrait")
async def portrait(
    name: str = Query("Böcek"),
    expr: str = Query("nötr"),
    color: str = Query("A3E635"),
    size: int = Query(512, ge=128, le=1024),
):
    color = "#" + "".join(c for c in color if c in "0123456789abcdefABCDEF")[:6]
    digest = hashlib.sha256(f"{name}{expr}".encode()).hexdigest()
    eye_style, eye_radius = EXPRESSION_EYES.get(expr, ("circle", 20))
    safe_name = html.escape(name)
    initials = "".join(part[0] for part in name.split()[:2]).upper() or "RL"
    glasses = digest[0] in "012345"
    hat = digest[1] in "0123"
    eye_y = 232
    if eye_style == "circle":
        eyes = (
            f'<circle cx="196" cy="{eye_y}" r="{eye_radius}" fill="#09090B"/>'
            f'<circle cx="316" cy="{eye_y}" r="{eye_radius}" fill="#09090B"/>'
            f'<circle cx="{196 + eye_radius // 3}" cy="{eye_y - eye_radius // 3}" r="5" fill="#F4F4F5"/>'
            f'<circle cx="{316 + eye_radius // 3}" cy="{eye_y - eye_radius // 3}" r="5" fill="#F4F4F5"/>'
        )
    else:
        eyes = (
            f'<path d="M172 {eye_y + eye_radius // 2} L220 {eye_y - eye_radius // 2}" stroke="#09090B" stroke-width="10" stroke-linecap="round"/>'
            f'<path d="M292 {eye_y - eye_radius // 2} L340 {eye_y + eye_radius // 2}" stroke="#09090B" stroke-width="10" stroke-linecap="round"/>'
        )
    glasses_svg = (
        f'<circle cx="196" cy="{eye_y}" r="48" fill="none" stroke="#09090B" stroke-width="7" opacity="0.8"/>'
        f'<circle cx="316" cy="{eye_y}" r="48" fill="none" stroke="#09090B" stroke-width="7" opacity="0.8"/>'
        f'<path d="M244 {eye_y} L268 {eye_y}" stroke="#09090B" stroke-width="7"/>'
        if glasses
        else ""
    )
    hat_svg = (
        '<path d="M150 196 Q256 120 362 196 L340 208 Q256 156 172 208 Z" fill="#09090B" opacity="0.85"/>'
        '<rect x="240" y="120" width="32" height="80" rx="16" fill="#09090B" opacity="0.85"/>'
        if hat
        else ""
    )
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512">
  <defs>
    <radialGradient id="g" cx="50%" cy="35%" r="70%">
      <stop offset="0%" stop-color="{color}" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#09090B" stop-opacity="1"/>
    </radialGradient>
  </defs>
  <rect width="512" height="512" rx="28" fill="#111114"/>
  <rect width="512" height="512" rx="28" fill="url(#g)"/>
  <path d="M182 160 Q150 90 108 72" stroke="{color}" stroke-width="10" fill="none" stroke-linecap="round" opacity="0.9"/>
  <path d="M330 160 Q362 90 404 72" stroke="{color}" stroke-width="10" fill="none" stroke-linecap="round" opacity="0.9"/>
  <ellipse cx="256" cy="300" rx="150" ry="170" fill="{color}" opacity="0.9"/>
  <ellipse cx="256" cy="320" rx="104" ry="120" fill="#09090B" opacity="0.18"/>
  {eyes}
  {glasses_svg}
  {hat_svg}
  <path d="M220 380 Q256 404 292 380" stroke="#09090B" stroke-width="8" fill="none" stroke-linecap="round" opacity="0.7"/>
  <circle cx="256" cy="470" r="26" fill="{color}" opacity="0.25"/>
  <text x="32" y="470" font-family="'JetBrains Mono', monospace" font-size="20" fill="{color}" opacity="0.8">{initials}</text>
  <text x="480" y="470" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="17" fill="#A1A1AA" opacity="0.7">{html.escape(expr)}</text>
  <title>{safe_name} — {html.escape(expr)}</title>
</svg>"""
    return Response(content=svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=600"})

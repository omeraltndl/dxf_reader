"""
Koordinat Parser — AutoCAD tarzı koordinat girişi.

Formatlar:
  10,20             → Mutlak (10, 20)
  @5,3              → Göreceli (last + 5, 3)
  @100<45           → Polar göreceli (last + 100mm, 45°)
  100<30            → Polar mutlak (origin + 100mm, 30°)

Komut satırından bir koordinat string'ini ayrıştırır.
"""

import math
import re
from typing import Optional, Tuple


class CoordParseError(Exception):
    pass


def parse_coordinate(text: str,
                      last_point: Optional[Tuple[float, float]] = None
                      ) -> Tuple[float, float]:
    """
    Koordinat string'ini ayrıştır.
    Returns: (x, y) mutlak dünya koordinatı.
    """
    text = text.strip()
    if not text:
        raise CoordParseError("Boş koordinat")

    relative = text.startswith("@")
    if relative:
        text = text[1:]
        if last_point is None:
            raise CoordParseError("Göreceli koordinat için referans yok")

    # Polar: dist<angle
    if "<" in text:
        parts = text.split("<", 1)
        try:
            dist = float(parts[0].strip().replace(",", "."))
            angle = float(parts[1].strip().replace(",", "."))
        except ValueError:
            raise CoordParseError(f"Polar koordinat anlaşılamadı: {text}")
        rad = math.radians(angle)
        dx = dist * math.cos(rad)
        dy = dist * math.sin(rad)
        if relative:
            return (last_point[0] + dx, last_point[1] + dy)
        return (dx, dy)

    # Kartezyen: x,y
    if "," in text:
        parts = text.split(",", 1)
        try:
            x = float(parts[0].strip())
            y = float(parts[1].strip())
        except ValueError:
            raise CoordParseError(f"Koordinat anlaşılamadı: {text}")
        if relative:
            return (last_point[0] + x, last_point[1] + y)
        return (x, y)

    # Sadece sayı = imleç yönünde mesafe (komut bağlamına göre)
    try:
        d = float(text)
        if last_point is None:
            return (d, 0)
        # Bu durumda yine cursor yönünde dist (caller halletmeli)
        return (last_point[0] + d, last_point[1])
    except ValueError:
        raise CoordParseError(f"Koordinat anlaşılamadı: {text}")


def format_coordinate(p: Tuple[float, float], decimals: int = 2) -> str:
    return f"{p[0]:.{decimals}f}, {p[1]:.{decimals}f}"

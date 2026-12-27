"""Compact HUD layout and bounded translucent panel backgrounds."""
from collections import OrderedDict
from dataclasses import dataclass

DEFAULT_HUD = 1  # MINIMAL


@dataclass(frozen=True)
class HudLayout:
    left: int
    bottom: int
    panel_width: int
    map_x: int
    map_y: int
    map_radius: int


def layout(width, height, camera):
    scale = min(width / 800, height / 600)
    margin = max(10, round(10 * scale))
    # In cockpit view the lower windshield edge is above the instruments.
    bottom = height - round(146 * scale) - margin if camera == 1 else height - margin
    radius = min(78, round((46 if camera == 1 else 58) * scale))
    map_x = width - margin - radius
    map_y = bottom - 24 - radius
    panel_width = min(620, width - 2 * radius - 3 * margin - 4)
    if camera == 1:
        panel_width = min(panel_width, round(width * .62))
    return HudLayout(margin, bottom, panel_width, map_x, map_y, radius)


class Panels:
    def __init__(self, pg, limit=48):
        self.pg = pg
        self.limit = limit
        self.cache = OrderedDict()

    def background(self, width, height, opacity=165):
        key = (width, height, opacity)
        if key not in self.cache:
            im = self.pg.Surface((width, height), self.pg.SRCALPHA)
            self.pg.draw.rect(im, (12, 18, 24, opacity), (0, 0, width, height), border_radius=5)
            self.cache[key] = im
            if len(self.cache) > self.limit:
                self.cache.popitem(last=False)
        self.cache.move_to_end(key)
        return self.cache[key]

    def draw(self, screen, cache, rows, x, bottom, max_width, opacity=165, progress=None):
        """Rows contain (font, text, color). Anchor at the lower left."""
        if not rows:
            return None
        images = [cache.render(font, text, color, max_width - 16) for font, text, color in rows]
        width = min(max_width, max(im.get_width() for im in images) + 16)
        height = 10 + sum(im.get_height() + 3 for im in images) + (9 if progress else 0)
        y = bottom - height
        screen.blit(self.background(width, height, opacity), (x, y))
        py = y + 5
        for im in images:
            screen.blit(im, (x + 8, py))
            py += im.get_height() + 3
        if progress:
            fraction, color = progress
            self.pg.draw.rect(screen, (56, 64, 74), (x + 8, py, width - 16, 5))
            self.pg.draw.rect(screen, color, (x + 8, py, int((width - 16) * max(0., min(1., fraction))), 5))
        return (x, y, width, height)

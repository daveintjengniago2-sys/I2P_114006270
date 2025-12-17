import pygame as pg

class Minimap:
    def __init__(self, map_obj, pos=(20, 20), scale_factor=0.08):
        """
        :param map_obj: The Map object (from src.core.map).
        :param pos: (x, y) position on the screen.
        :param scale_factor: Scale (0.08 = 8%).
        """
        self.pos = pos
        self.scale = scale_factor
        
        # We will create the surface in update_map
        self.surface = None
        self.rect = None
        
        # Load the initial map
        self.update_map(map_obj)

    def update_map(self, map_obj):
        """
        Takes the Map object, finds its pre-rendered surface, 
        and creates a scaled-down version.
        """
        # 1. Get the full-size image of the map
        # Your map.py stores the full render in self._surface
        if hasattr(map_obj, "_surface"):
            full_image = map_obj._surface
        else:
            # Fallback if _surface is missing (shouldn't happen with your code)
            full_image = pg.Surface((100, 100))
            full_image.fill((50, 50, 50))

        # 2. Calculate new size
        original_w = full_image.get_width()
        original_h = full_image.get_height()
        
        new_w = int(original_w * self.scale)
        new_h = int(original_h * self.scale)
        
        # 3. Create the smooth mini-image
        # smoothscale looks better than scale for minimaps (prevents flickering pixels)
        self.surface = pg.transform.smoothscale(full_image, (new_w, new_h))
        
        # 4. Create border rect
        self.rect = self.surface.get_rect(topleft=self.pos)

    def draw(self, screen, player_world_pos):
        if not self.surface:
            return

        # 1. Draw the map image
        screen.blit(self.surface, self.pos)
        
        # 2. Draw border
        pg.draw.rect(screen, (255, 255, 255), self.rect, 2)
        
        # 3. Draw Player Dot
        px = (player_world_pos.x * self.scale) + self.pos[0]
        py = (player_world_pos.y * self.scale) + self.pos[1]
        
        # Red dot with white outline for visibility
        pg.draw.circle(screen, (255, 255, 255), (int(px), int(py)), 4)
        pg.draw.circle(screen, (255, 0, 0), (int(px), int(py)), 3)
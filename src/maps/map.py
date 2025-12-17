import pygame as pg
import pytmx
import random 

from src.utils import load_tmx, Position, GameSettings, PositionCamera, Teleport

class Map:
    # Map Properties
    path_name: str
    tmxdata: pytmx.TiledMap
    # Position Argument
    spawn: Position
    teleporters: list[Teleport]
    # Rendering Properties
    _surface: pg.Surface
    _collision_map: list[pg.Rect]
    
    # NEW: Split bushes into safe and danger zones
    _safe_bushes: list[pg.Rect] 
    _danger_bushes: list[pg.Rect]

    def __init__(self, path: str, tp: list[Teleport], spawn: Position):
        self.path_name = path
        self.tmxdata = load_tmx(path)
        self.spawn = spawn
        self.teleporters = tp

        pixel_w = self.tmxdata.width * GameSettings.TILE_SIZE
        pixel_h = self.tmxdata.height * GameSettings.TILE_SIZE

        # Prebake the map
        self._surface = pg.Surface((pixel_w, pixel_h), pg.SRCALPHA)
        self._render_all_layers(self._surface)
        
        # Prebake the collision map (Walls/Houses)
        self._collision_map = self._create_collision_map()
        
        # Prebake the bush maps (Split into Safe vs Danger)
        self._safe_bushes, self._danger_bushes = self._create_bush_maps()

    def update(self, dt: float):
        return

    def draw(self, screen: pg.Surface, camera: PositionCamera):
        screen.blit(self._surface, camera.transform_position(Position(0, 0)))
        
        # Draw the hitboxes collision map
        if GameSettings.DRAW_HITBOXES:
            # 1. Walls (Red) - Commented out to focus on BUSHES specifically
            # for rect in self._collision_map:
            #     pg.draw.rect(screen, (255, 0, 0), camera.transform_rect(rect), 1)
            
            # 2. Safe Bushes (Green) - No Pokemon here
            for rect in self._safe_bushes:
                pg.draw.rect(screen, (0, 255, 0), camera.transform_rect(rect), 1)

            # 3. Danger Bushes (Orange) - Pokemon are here!
            for rect in self._danger_bushes:
                # Fill slightly so it's easier to see
                target = camera.transform_rect(rect)
                s = pg.Surface((target.w, target.h))
                s.set_alpha(100)
                s.fill((255, 165, 0)) # Orange
                screen.blit(s, target)
                pg.draw.rect(screen, (255, 165, 0), target, 2)
        
    def check_collision(self, rect: pg.Rect) -> bool:
        '''
        Return True if collide if rect param collide with self._collision_map
        '''
        for collision_rect in self._collision_map:
            if rect.colliderect(collision_rect):
                return True
        return False

    def check_danger_bush(self, rect: pg.Rect) -> bool:
        '''
        Return True if rect param overlaps with a bush that has a Pokemon
        '''
        index = rect.collidelist(self._danger_bushes)
        return index != -1
    def check_teleport(self, pos: Position) -> Teleport | None:
            # Create a Hitbox for the player at their current position
            # We assume the player is the size of a tile
            player_rect = pg.Rect(
                pos.x, 
                pos.y, 
                GameSettings.TILE_SIZE, 
                GameSettings.TILE_SIZE
            )

            for teleport in self.teleporters:
                # Create a Hitbox for the teleport trigger
                teleport_rect = pg.Rect(
                    teleport.pos.x, 
                    teleport.pos.y, 
                    GameSettings.TILE_SIZE, 
                    GameSettings.TILE_SIZE
                )
                
                # Check if the player's box overlaps the teleport box at all
                # This fixes the issue where walls prevent you from "centering" on the door
                if player_rect.colliderect(teleport_rect):
                    return teleport
                    
            return None
    
    def _render_all_layers(self, target: pg.Surface) -> None:
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                self._render_tile_layer(target, layer)
 
    def _render_tile_layer(self, target: pg.Surface, layer: pytmx.TiledTileLayer) -> None:
        for x, y, gid in layer:
            if gid == 0:
                continue
            image = self.tmxdata.get_tile_image_by_gid(gid)
            if image is None:
                continue

            image = pg.transform.scale(image, (GameSettings.TILE_SIZE, GameSettings.TILE_SIZE))
            target.blit(image, (x * GameSettings.TILE_SIZE, y * GameSettings.TILE_SIZE))
    
    def _create_collision_map(self) -> list[pg.Rect]:
        rects = []
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer) and ("collision" in layer.name.lower() or "house" in layer.name.lower()):
                for x, y, gid in layer:
                    if gid != 0:
                        rects.append(pg.Rect(
                            x * GameSettings.TILE_SIZE,
                            y * GameSettings.TILE_SIZE,
                            GameSettings.TILE_SIZE,
                            GameSettings.TILE_SIZE
                        ))
        return rects

    # NEW: Create TWO lists of rects
    def _create_bush_maps(self) -> tuple[list[pg.Rect], list[pg.Rect]]:
        safe = []
        danger = []
        
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer) and "bush" in layer.name.lower():
                for x, y, gid in layer:
                    if gid != 0:
                        rect = pg.Rect(
                            x * GameSettings.TILE_SIZE,
                            y * GameSettings.TILE_SIZE,
                            GameSettings.TILE_SIZE,
                            GameSettings.TILE_SIZE
                        )
                        
                        # Decide randomly if this specific bush has a Pokemon
                        # 30% chance for a bush to be "Dangerous"
                        if random.random() < 0.3:
                            danger.append(rect)
                        else:
                            safe.append(rect)
                            
        return safe, danger

    @classmethod
    def from_dict(cls, data: dict) -> "Map":
        tp = [Teleport.from_dict(t) for t in data["teleport"]]
        pos = Position(data["player"]["x"] * GameSettings.TILE_SIZE, data["player"]["y"] * GameSettings.TILE_SIZE)
        return cls(data["path"], tp, pos)

    def to_dict(self):
        return {
            "path": self.path_name,
            "teleport": [t.to_dict() for t in self.teleporters],
            "player": {
                "x": self.spawn.x // GameSettings.TILE_SIZE,
                "y": self.spawn.y // GameSettings.TILE_SIZE,
            }
        }
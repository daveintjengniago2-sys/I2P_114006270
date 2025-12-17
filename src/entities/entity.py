from __future__ import annotations
import pygame as pg
from typing import override
from src.sprites import Animation
from src.utils import Position, PositionCamera, Direction, GameSettings
from src.core import GameManager


class Entity:
    animation: Animation
    direction: Direction
    position: Position
    game_manager: GameManager
    sprite_name: str  # Stores the specific character ID (e.g., 'ow1', 'ow2')
    
    def __init__(self, x: float, y: float, game_manager: GameManager, sprite_name: str = "ow1") -> None:
        self.sprite_name = sprite_name
        
        # Dynamically load the correct image based on sprite_name
        self.animation = Animation(
            f"character/{self.sprite_name}.png", ["down", "left", "right", "up"], 4,
            (GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
        )
        
        self.position = Position(x, y)
        self.direction = Direction.DOWN
        self.animation.update_pos(self.position)
        self.game_manager = game_manager

    def update(self, dt: float) -> None:
        self.animation.update_pos(self.position)
        self.animation.update(dt)
        
    def draw(self, screen: pg.Surface, camera: PositionCamera) -> None:
        self.animation.draw(screen, camera)
        if GameSettings.DRAW_HITBOXES:
            self.animation.draw_hitbox(screen, camera)
        
    @staticmethod
    def _snap_to_grid(value: float) -> int:
        return round(value / GameSettings.TILE_SIZE) * GameSettings.TILE_SIZE
    
    @property
    def camera(self) -> PositionCamera:
        '''
        [TODO HACKATHON 3]
        Implement the correct algorithm of player camera
        ''' 
        
        camera_x = self.position.x - (GameSettings.SCREEN_WIDTH)// 2
        camera_y = self.position.y - (GameSettings.SCREEN_HEIGHT)// 2
        
        
        return PositionCamera((int(camera_x)), (int(camera_y)))
        
    def to_dict(self) -> dict[str, object]:
        return {
            "x": self.position.x / GameSettings.TILE_SIZE,
            "y": self.position.y / GameSettings.TILE_SIZE,
            "sprite_name": self.sprite_name  # Save the sprite name to JSON
        }
        
    @classmethod
    def from_dict(cls, data: dict[str, float | int | str], game_manager: GameManager) -> Entity:
        x = float(data["x"])
        y = float(data["y"])
        # Load sprite_name from data, default to "ow1" if missing
        sprite_name = str(data.get("sprite_name", "ow1"))
        return cls(x * GameSettings.TILE_SIZE, y * GameSettings.TILE_SIZE, game_manager, sprite_name)
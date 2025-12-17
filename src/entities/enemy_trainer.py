from __future__ import annotations
import pygame
from enum import Enum
from dataclasses import dataclass
from typing import override

from .entity import Entity
from src.sprites import Sprite
from src.core import GameManager
from src.core.services import input_manager, scene_manager
from src.utils import GameSettings, Direction, Position, PositionCamera

class EnemyTrainerClassification(Enum):
    STATIONARY = "stationary"

@dataclass
class IdleMovement:
    def update(self, enemy: "EnemyTrainer", dt: float) -> None:
        return

class EnemyTrainer(Entity):
    classification: EnemyTrainerClassification
    max_tiles: int | None
    _movement: IdleMovement
    warning_sign: Sprite
    detected: bool
    los_direction: Direction

    @override
    def __init__(
        self,
        x: float,
        y: float,
        game_manager: GameManager,
        classification: EnemyTrainerClassification = EnemyTrainerClassification.STATIONARY,
        max_tiles: int | None = 2,
        facing: Direction | None = None,
        sprite_name: str = "ow2"  # Default enemy sprite
    ) -> None:
        # Pass sprite_name to the Entity constructor
        super().__init__(x, y, game_manager, sprite_name=sprite_name)
        
        self.classification = classification
        self.max_tiles = max_tiles
        if classification == EnemyTrainerClassification.STATIONARY:
            self._movement = IdleMovement()
            if facing is None:
                raise ValueError("Idle EnemyTrainer requires a 'facing' Direction at instantiation")
            self._set_direction(facing)
        else:
            raise ValueError("Invalid classification")
        
        self.warning_sign = Sprite("exclamation.png", (GameSettings.TILE_SIZE // 2, GameSettings.TILE_SIZE // 2))
        self.warning_sign.update_pos(Position(x + GameSettings.TILE_SIZE // 4, y - GameSettings.TILE_SIZE // 2))
        self.detected = False

    @override
    def update(self, dt: float) -> None:
        self._movement.update(self, dt)
        self._has_los_to_player()
        
        # --- BATTLE TRIGGER LOGIC ---
        if self.detected and input_manager.key_pressed(pygame.K_SPACE):
            
            # 1. Get Player Pokemon (Safe Access)
            player_pokemon = None
            if hasattr(self.game_manager.bag, '_monsters_data'):
                if len(self.game_manager.bag._monsters_data) > 0:
                    player_pokemon = self.game_manager.bag._monsters_data[0]

            # 2. Get Scene and Setup Battle
            battle_scene = scene_manager.get_scene("battle")
            
            if battle_scene:
                # We pass 'None' for the enemy because BattleScene generates its own random enemy.
                # We pass 'player_pokemon' (which might be None if bag is empty).
                battle_scene.setup_battle(player_pokemon, None, self.game_manager)
                scene_manager.change_scene("battle")
            else:
                print("Error: Battle scene not found! Did you register it?")
        # -----------------------------

        self.animation.update_pos(self.position)

    @override
    def draw(self, screen: pygame.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        if self.detected:
            self.warning_sign.draw(screen, camera)
        if GameSettings.DRAW_HITBOXES:
            los_rect = self._get_los_rect()
            if los_rect is not None:
                pygame.draw.rect(screen, (255, 255, 0), camera.transform_rect(los_rect), 1)

    def _set_direction(self, direction: Direction) -> None:
        self.direction = direction
        if direction == Direction.RIGHT:
            self.animation.switch("right")
        elif direction == Direction.LEFT:
            self.animation.switch("left")
        elif direction == Direction.DOWN:
            self.animation.switch("down")
        else:
            self.animation.switch("up")
        self.los_direction = self.direction

    def _get_los_rect(self) -> pygame.Rect | None:
        tiles = GameSettings.TILE_SIZE
        count = max(1, self.max_tiles or 1) 
        length = count * tiles

        if self.los_direction == Direction.UP:
            return pygame.Rect(self.position.x, self.position.y - length, tiles, length)
        elif self.los_direction == Direction.DOWN:
            return pygame.Rect(self.position.x, self.position.y + tiles, tiles, length)
        elif self.los_direction == Direction.RIGHT:
            return pygame.Rect(self.position.x + tiles, self.position.y, length, tiles)
        elif self.los_direction == Direction.LEFT:
            return pygame.Rect(self.position.x - length, self.position.y, length, tiles)
        return None

    def _has_los_to_player(self) -> None:
        player = self.game_manager.player
        if player is None:
            self.detected = False
            return
        los_rect = self._get_los_rect()
        if los_rect is None:
            self.detected = False
            return
        
        player_box = pygame.Rect(player.position.x , player.position.y , GameSettings.TILE_SIZE , GameSettings.TILE_SIZE)
        self.detected = los_rect.colliderect(player_box)

    @classmethod
    @override
    def from_dict(cls, data: dict, game_manager: GameManager) -> "EnemyTrainer":
        classification = EnemyTrainerClassification(data.get("classification", "stationary"))
        max_tiles = data.get("max_tiles")
        facing_val = data.get("facing")
        
        # EXTRACT SPRITE NAME FROM DATA
        sprite_name = data.get("sprite_name", "ow2") 

        facing: Direction | None = None
        if facing_val is not None:
            if isinstance(facing_val, str):
                facing = Direction[facing_val]
            elif isinstance(facing_val, Direction):
                facing = facing_val
        if facing is None and classification == EnemyTrainerClassification.STATIONARY:
            facing = Direction.DOWN
            
        return cls(
            data["x"] * GameSettings.TILE_SIZE,
            data["y"] * GameSettings.TILE_SIZE,
            game_manager,
            classification,
            max_tiles,
            facing,
            sprite_name=sprite_name # Pass sprite_name to constructor
        )

    @override
    def to_dict(self) -> dict[str, object]:
        base: dict[str, object] = super().to_dict()
        base["classification"] = self.classification.value
        base["facing"] = self.direction.name
        base["max_tiles"] = self.max_tiles
        # 'sprite_name' is automatically added by super().to_dict()
        return base
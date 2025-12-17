from __future__ import annotations
import pygame as pg
from .entity import Entity
from src.core.services import input_manager
from src.utils import Position, PositionCamera, GameSettings, Logger
from src.core import GameManager
import math
from typing import override
from collections import deque

class Player(Entity):
    speed: float = 4.0 * GameSettings.TILE_SIZE
    game_manager: GameManager

    def __init__(self, x: float, y: float, game_manager: GameManager) -> None:
        super().__init__(x, y, game_manager, sprite_name="ow1")
        self.tp_timer = 0.0
        # New attributes for pathfinding
        self.path_queue: list[Position] = [] 
        self.is_auto_moving = False

    def move_to(self, target_grid_x: int, target_grid_y: int):
        """Initiates BFS pathfinding to a specific grid coordinate."""
        start_x = int(self.position.x // GameSettings.TILE_SIZE)
        start_y = int(self.position.y // GameSettings.TILE_SIZE)
        
        path_nodes = self._bfs((start_x, start_y), (target_grid_x, target_grid_y))
        
        if path_nodes:
            self.path_queue = []
            # Convert grid coordinates back to world positions (centered on tile)
            for px, py in path_nodes:
                world_pos = Position(px * GameSettings.TILE_SIZE, py * GameSettings.TILE_SIZE)
                self.path_queue.append(world_pos)
            
            # Skip the first node if it's the current position
            if len(self.path_queue) > 0:
                self.path_queue.pop(0)
                
            self.is_auto_moving = True
            
            # --- PREVIOUS FIX: Prevent immediate teleportation (stuck at door) ---
            self.tp_timer = 1.0 
            
            Logger.info(f"Path found! Moving to {target_grid_x}, {target_grid_y}")
        else:
            Logger.info("No path found to target.")

    def _bfs(self, start: tuple[int, int], target: tuple[int, int]) -> list[tuple[int, int]]:
        """Breadth-First Search to find path."""
        queue = deque([start])
        came_from = {start: None}
        
        # Directions: Up, Down, Left, Right
        directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]
        
        found = False
        
        while queue:
            current = queue.popleft()
            
            if current == target:
                found = True
                break
            
            for dx, dy in directions:
                next_node = (current[0] + dx, current[1] + dy)
                
                if next_node not in came_from:
                    # check collision: Create a temporary rect for the grid check
                    check_rect = pg.Rect(
                        next_node[0] * GameSettings.TILE_SIZE, 
                        next_node[1] * GameSettings.TILE_SIZE, 
                        GameSettings.TILE_SIZE, 
                        GameSettings.TILE_SIZE
                    )
                    
                    # If NOT collision, add to queue
                    if not self.game_manager.check_collision(check_rect):
                        queue.append(next_node)
                        came_from[next_node] = current
        
        if not found:
            return []
            
        # Reconstruct path
        path = []
        curr = target
        while curr is not None:
            path.append(curr)
            curr = came_from[curr]
        path.reverse()
        return path

    @override
    def update(self, dt: float) -> None:
        dis = Position(0, 0)
        
        if self.tp_timer > 0:
            self.tp_timer -= dt
            
        # --- AUTO MOVEMENT LOGIC ---
        if self.is_auto_moving and self.path_queue:
            target = self.path_queue[0]
            dx = target.x - self.position.x
            dy = target.y - self.position.y
            dist = math.sqrt(dx**2 + dy**2)
            
            # If close enough to the target node, snap and move to next
            if dist < (self.speed * dt):
                self.position.x = target.x
                self.position.y = target.y
                self.path_queue.pop(0)
                if not self.path_queue:
                    self.is_auto_moving = False # Arrived
            else:
                # Normalize and apply speed
                move_x = (dx / dist) * self.speed
                move_y = (dy / dist) * self.speed
                
                dis.x = move_x
                dis.y = move_y
                
                # Update animation based on auto-move direction
                if abs(dx) > abs(dy):
                    self.animation.switch("right" if dx > 0 else "left")
                else:
                    self.animation.switch("down" if dy > 0 else "up")

            # Cancel auto-move if any key is pressed
            if (input_manager.key_down(pg.K_LEFT) or input_manager.key_down(pg.K_RIGHT) or 
                input_manager.key_down(pg.K_UP) or input_manager.key_down(pg.K_DOWN)):
                self.is_auto_moving = False
                self.path_queue = []

        # --- MANUAL INPUT LOGIC (Only if not auto-moving) ---
        elif not self.is_auto_moving:
            if input_manager.key_down(pg.K_LEFT) or input_manager.key_down(pg.K_a):
                dis.x -= Player.speed
                self.animation.switch("left")
            if input_manager.key_down(pg.K_RIGHT) or input_manager.key_down(pg.K_d):
                dis.x += Player.speed
                self.animation.switch("right")
            if input_manager.key_down(pg.K_UP) or input_manager.key_down(pg.K_w):
                dis.y -= Player.speed
                self.animation.switch("up")
            if input_manager.key_down(pg.K_DOWN) or input_manager.key_down(pg.K_s):
                dis.y += Player.speed
                self.animation.switch("down")
            if input_manager.key_down(pg.K_LSHIFT):
                dis.x *= 3
                dis.y *= 3
            
            if dis.x != 0 and dis.y != 0:
                dis.x /= math.sqrt(2)
                dis.y /=  math.sqrt(2)

        # Apply movement
        if self.is_auto_moving:
            self.position.x += dis.x * dt
            self.position.y += dis.y * dt
            self.animation.update_pos(self.position)
        else:
            # Original collision/movement logic for manual input
            temp_x = self.position.x
            temp_y = self.position.y
            
            self.position.x += dis.x * dt
            self.animation.update_pos(self.position)
            if self.game_manager.check_collision(self.animation.rect):
                self.position.x = self._snap_to_grid(temp_x)

            self.position.y += dis.y * dt
            self.animation.update_pos(self.position)
            if self.game_manager.check_collision(self.animation.rect):
                self.position.y = self._snap_to_grid(temp_y)
        
        # Check teleportation
        tp = self.game_manager.current_map.check_teleport(self.position)
        
        # --- NEW FIX: IGNORE BUSHES (ENCOUNTERS) DURING AUTO-MOVE ---
        if (dis.x != 0 or dis.y != 0) and not self.is_auto_moving:
            self.game_manager.check_encounter(self.animation.rect)
        # ------------------------------------------------------------
            
        if tp and self.tp_timer <= 0:
            dest = tp.destination
            # Stop auto move on map switch
            self.is_auto_moving = False
            self.path_queue = []
            self.game_manager.switch_map(dest, tp.target_pos)
              
        super().update(dt)

    @override
    def draw(self, screen: pg.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        
    @override
    def to_dict(self) -> dict[str, object]:
        return super().to_dict()
    
    @classmethod
    @override
    def from_dict(cls, data: dict[str, object], game_manager: GameManager) -> Player:
        return cls(data["x"] * GameSettings.TILE_SIZE, data["y"] * GameSettings.TILE_SIZE, game_manager)
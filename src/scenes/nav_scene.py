import pygame as pg
import math
from typing import override
from src.interface.components import Button
from src.scenes.scene import Scene
from src.utils import GameSettings, Position
from src.core.services import scene_manager, input_manager
from src.core.managers import GameManager
from src.sprites import Sprite

class Nav_scene(Scene):
    def __init__(self, game_manager: GameManager): 
        super().__init__()
        self.game_manager = game_manager 
        
        # Text 
        self.font = pg.font.Font("assets/fonts/minecraft.ttf", 18)
        
        # Border 
        self.border = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 400))
        self.border.update_pos(Position(355, 145))
        
        # Dark surface
        self.dark_surface = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))
        
        self.show_nav = False
        
        self.x_btn = Button(
            "UI/button_x.png" , "UI/button_x_hover.png",
            x=865, y=170, width=40, height=40,
            on_click=self.button_x_close
        )
        
        # List to hold dynamic buttons: Stores tuples of (Button, LabelText, CenterPosition)
        self.nav_buttons = []

    def create_buttons(self):
        """Generates buttons based on the current map's teleporters."""
        self.nav_buttons = []
        
        if not self.game_manager.current_map:
            return

        # Get unique destinations
        unique_destinations = {}
        
        if hasattr(self.game_manager.current_map, 'teleporters'):
            for tp in self.game_manager.current_map.teleporters:
                dest_name = tp.destination
                if dest_name not in unique_destinations:
                    unique_destinations[dest_name] = tp

        # Start position for buttons
        start_x = 400
        start_y = 200
        padding_x = 100
        
        index = 0
        for dest, tp in unique_destinations.items():
            label_text = dest.replace(".tmx", "").capitalize()
            
            # Calculate grid coordinates for the target teleporter
            target_grid_x = int(tp.pos.x // GameSettings.TILE_SIZE)
            target_grid_y = int(tp.pos.y // GameSettings.TILE_SIZE)
            
            # Create closure for callback
            def make_callback(tx, ty):
                return lambda: self.trigger_move(tx, ty)

            # Define button dimensions
            btn_x = start_x + (index * padding_x)
            btn_y = start_y
            btn_w = 80
            btn_h = 88

            btn = Button(
                "UI/nav.png", 
                "UI/nav_hov.png",
                x=btn_x, 
                y=btn_y, 
                width=btn_w, 
                height=btn_h,
                on_click=make_callback(target_grid_x, target_grid_y)
            )
            
            # Calculate and store the center manually to avoid AttributeErrors later
            center_pos = (btn_x + btn_w // 2, btn_y + btn_h // 2)
            
            # Store everything we need to draw
            self.nav_buttons.append((btn, label_text, center_pos))
            index += 1

    def trigger_move(self, x, y):
        self.show_nav = False
        if self.game_manager.player:
            self.game_manager.player.move_to(x, y)

    def button_x_close(self):
        self.show_nav = False
        
    @override
    def update(self, dt: float):
        if self.show_nav:
            self.x_btn.update(dt)
            # Update dynamic buttons (Ignore label and pos during update)
            for btn, _, _ in self.nav_buttons:
                btn.update(dt)

    @override
    def draw(self, screen: pg.Surface):
        if not self.show_nav:
            return
        
        screen.blit(self.dark_surface, (0, 0))
        self.border.draw(screen)
        self.x_btn.draw(screen)
        
        # Draw dynamic buttons and their labels
        for btn, label, center_pos in self.nav_buttons:
            btn.draw(screen)
            
            # Render Text using the stored center position
            text_surf = self.font.render(label, True, (0, 0, 0))
            text_rect = text_surf.get_rect(center=center_pos)
            screen.blit(text_surf, text_rect)
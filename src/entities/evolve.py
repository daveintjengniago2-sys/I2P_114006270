from __future__ import annotations
import pygame
from typing import override, Any

from .entity import Entity
from src.core import GameManager
from src.core.services import input_manager
from src.utils import GameSettings, PositionCamera, Position
from src.interface.components import Button
from src.sprites import Sprite

# We need the registry to know WHAT it evolves into
from src.data.pokemon import GameRegistry 

class Evolver(Entity):
    interaction_range: float
    facing_direction: str 
    
    # UI State
    show_notification: bool
    show_ui: bool
    
    # Assets
    font_title: pygame.font.Font
    font_text: pygame.font.Font
    font_small: pygame.font.Font
    notification_text: pygame.Surface
    
    # UI Components
    background: Sprite
    dark_surface: pygame.Surface
    close_button: Button
    
    # Store UI data structure: list of dicts
    evolution_entries: list[dict] 
    
    # Data Registry
    registry: GameRegistry

    # Icons
    dna_icon: Sprite 

    # Pricing Constants
    PRICE_PHASE_1 = 500   # Cost for Base -> Stage 1
    PRICE_PHASE_2 = 1500  # Cost for Stage 1 -> Stage 2

    @override
    def __init__(
        self,
        x: float,
        y: float,
        game_manager: GameManager,
        sprite_name: str = "ow6",
        facing: str = "down",
        **kwargs 
    ) -> None:
        super().__init__(x, y, game_manager, sprite_name=sprite_name)
        
        self.registry = GameRegistry()

        self.interaction_range = GameSettings.TILE_SIZE * 2.0
        self.facing_direction = facing.lower()
        self.animation.switch(self.facing_direction)

        # UI State
        self.show_notification = False
        self.show_ui = False
        self.evolution_entries = []

        # Fonts
        self.font_title = pygame.font.Font("assets/fonts/minecraft.ttf", 32)
        self.font_text = pygame.font.Font("assets/fonts/minecraft.ttf", 24)
        self.font_small = pygame.font.Font("assets/fonts/minecraft.ttf", 18)

        # Notifications
        self.notification_text = self.font_text.render("Press SPACE to interact", True, (255, 255, 255))

        # UI Layout Assets
        self.background = Sprite("UI/raw/UI_Flat_Frame03a.png", (600, 550))
        self.background.update_pos(Position(340, 100)) 

        self.dark_surface = pygame.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))

        # Overhead Icon
        self.dna_icon = Sprite("ingame_ui/options5.png", (40, 40)) 
        self.dna_icon.update_pos(Position(x + 10, y - 40))

        # --- UI Buttons ---
        self.close_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png", 
            x=885, y=120, width=40, height=40, 
            on_click=self.close_ui
        )

    def _get_player_funds(self) -> int:
        # Access the raw items list from the bag
        items = getattr(self.game_manager.bag, '_items_data', [])
        
        for item in items:
            # Check for "Coins"
            if item.get("name") == "Coins":
                return item.get("count", 0)
        return 0

    def _deduct_player_funds(self, amount: int):

        items = getattr(self.game_manager.bag, '_items_data', [])
        for item in items:
            if item.get("name") == "Coins":
                item["count"] = item.get("count", 0) - amount
                if item["count"] < 0: item["count"] = 0
                return

    def get_evolution_details(self, monster_data: dict) -> tuple[int, str, Any]:

        current_name = monster_data.get('name', 'Unknown')
        p_id = monster_data.get('id', current_name.lower())
        
        current_p_data = self.registry.get_pokemon(p_id)
        
        cost = self.PRICE_PHASE_1
        next_name = "???"
        next_p_data_obj = None
        
        if current_p_data:
            # 1. Determine Next Name & Object
            if current_p_data.evolution_next:
                next_p_data_obj = self.registry.get_pokemon(current_p_data.evolution_next)
                if next_p_data_obj:
                    next_name = next_p_data_obj.name
            
            # 2. Determine Cost based on Phase
            if getattr(current_p_data, 'evolution_prev', None):
                cost = self.PRICE_PHASE_2
            else:
                cost = self.PRICE_PHASE_1
                
        return cost, next_name, next_p_data_obj

    def refresh_evolve_list(self):
        self.evolution_entries.clear()
        
        monsters = getattr(self.game_manager.bag, '_monsters_data', []) 
        player_money = self._get_player_funds()
        
        eligible_monsters = [m for m in monsters if m.get('ready_to_evolve') is True]

        base_y = 220
        for i, mon in enumerate(eligible_monsters):
            cost, next_name, next_p_data = self.get_evolution_details(mon)
            can_afford = player_money >= cost
            
            # --- 1. Create Current Sprite ---
            try:
                cur_sprite = Sprite(mon.get('sprite_path', ''), (50, 50))
            except:
                cur_sprite = None

            # --- 2. Create Next Sprite ---
            next_sprite = None
            if next_p_data:
                try:
                    next_sprite = Sprite(next_p_data.sprite_path, (50, 50))
                except:
                    next_sprite = None

            # --- 3. Create Button ---
            btn = Button(
                "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png",
                x=720, y=base_y + (i * 80), width=100, height=40,
                on_click=lambda m=mon, c=cost: self.perform_evolution(m, c)
            )
            
            self.evolution_entries.append({
                "monster": mon,
                "button": btn,
                "cost": cost,
                "next_name": next_name,
                "affordable": can_afford,
                "cur_sprite": cur_sprite,
                "next_sprite": next_sprite
            })

    def perform_evolution(self, monster_data: dict, cost: int):
        """
        Executes the evolution if money allows.
        """
        current_money = self._get_player_funds()
        
        if current_money < cost:
            print(f"Not enough money! Need {cost}, have {current_money}")
            return 

        current_name = monster_data.get('name', 'Unknown')
        p_id = monster_data.get('id', current_name.lower())
        current_p_data = self.registry.get_pokemon(p_id)
        
        if current_p_data and current_p_data.evolution_next:
            next_id = current_p_data.evolution_next
            next_p_data = self.registry.get_pokemon(next_id)
            
            if next_p_data:
                print(f"Evolving {current_name} -> {next_p_data.name} for ${cost}!")
                
                # --- DEDUCT MONEY ---
                self._deduct_player_funds(cost)

                # --- UPDATE THE POKEMON DICT IN PLACE ---
                monster_data['id'] = next_id
                monster_data['name'] = next_p_data.name
                monster_data['sprite_path'] = next_p_data.sprite_path
                monster_data['element_type'] = next_p_data.element_type
                
                # Reset flag
                monster_data['ready_to_evolve'] = False 
                
                # --- LEVEL UP & XP LOGIC ---
                current_level = monster_data.get('level', 1)
                new_level = current_level + 1
                monster_data['level'] = new_level
                monster_data['xp'] = 0
                
                current_max_xp = monster_data.get('max_xp', 100)
                monster_data['max_xp'] = int(current_max_xp * 1.5)

                old_max_hp = monster_data.get('max_hp', 10)
                new_max_hp = new_level * 10
                monster_data['max_hp'] = new_max_hp
                
                hp_gain = new_max_hp - old_max_hp
                monster_data['hp'] = monster_data.get('hp', 0) + hp_gain

                # Refresh the UI list
                self.refresh_evolve_list()
        else:
            print(f"Error: Could not find evolution data for {current_name} (ID: {p_id})")

    @override
    def update(self, dt: float) -> None:
        self.animation.update_pos(self.position)
        is_close = self._is_player_close()

        if self.show_ui:
            if not is_close:
                self.close_ui()
                return
            
            self.close_button.update(dt)
            for entry in self.evolution_entries:
                entry["button"].update(dt)
                
            if input_manager.key_pressed(pygame.K_ESCAPE):
                self.close_ui()
            return

        if is_close:
            self.show_notification = True
            if input_manager.key_pressed(pygame.K_SPACE):
                self.show_ui = True
                self.show_notification = False
                self.refresh_evolve_list()
        else:
            self.show_notification = False

    def _is_player_close(self) -> bool:
        player = self.game_manager.player
        if not player: return False
        dx, dy = self.position.x - player.position.x, self.position.y - player.position.y
        return (dx*dx + dy*dy) <= (self.interaction_range ** 2)

    def close_ui(self):
        self.show_ui = False

    @override
    def draw(self, screen: pygame.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        
        self.dna_icon.draw(screen, camera)

        if self.show_notification and not self.show_ui:
            text_rect = self.notification_text.get_rect(center=(GameSettings.SCREEN_WIDTH // 2, GameSettings.SCREEN_HEIGHT - 100))
            screen.blit(self.notification_text, text_rect)

        if self.show_ui:
            screen.blit(self.dark_surface, (0, 0))
            self.background.draw(screen)
            self.close_button.draw(screen)

            header_surf = self.font_title.render("EVOLUTION LAB", True, (255, 255, 255))
            screen.blit(header_surf, (380, 130)) 
            
            # Show Player Money
            money_val = self._get_player_funds()
            money_surf = self.font_text.render(f"Coins: ${money_val}", True, (255, 215, 0))
            screen.blit(money_surf, (400, 180))

            if not self.evolution_entries:
                empty_msg = self.font_text.render("No Pokemon ready.", True, (200, 200, 200))
                screen.blit(empty_msg, (420, 300))
            
            base_y = 220
            for i, entry in enumerate(self.evolution_entries):
                y_pos = base_y + (i * 80)
                mon = entry["monster"]
                
                # --- DRAW VISUALS ---
                if entry["cur_sprite"]:
                    entry["cur_sprite"].update_pos(Position(370, y_pos - 5))
                    entry["cur_sprite"].draw(screen)
                
                arrow_surf = self.font_text.render("->", True, (200, 200, 200))
                screen.blit(arrow_surf, (430, y_pos + 10))

                if entry["next_sprite"]:
                    entry["next_sprite"].update_pos(Position(460, y_pos - 5))
                    entry["next_sprite"].draw(screen)
                else:
                    q_surf = self.font_title.render("?", True, (150, 150, 150))
                    screen.blit(q_surf, (470, y_pos + 5))

                # --- DRAW TEXT INFO ---
                evolution_str = f"{entry['next_name']}"
                name_surf = self.font_text.render(evolution_str, True, (255, 255, 255))
                screen.blit(name_surf, (520, y_pos + 5))
                
                color = (100, 255, 100) if entry["affordable"] else (255, 80, 80)
                cost_str = f"${entry['cost']}"
                info_surf = self.font_small.render(cost_str, True, color)
                screen.blit(info_surf, (520, y_pos + 30))
                
                # --- DRAW BUTTON & TEXT ---
                entry["button"].draw(screen)
                
                # Change text color to BLACK/DARK GREY for visibility on light buttons
                btn_color = (0, 0, 0) if entry["affordable"] else (100, 100, 100)
                
                # Use font_small (18) to ensure it fits comfortably within the button
                btn_text = self.font_small.render("Evolve", True, btn_color)
                
                # Center Text in Button (x=720, w=100 -> center x=770; y=y_pos, h=40 -> center y=y_pos+20)
                text_rect = btn_text.get_rect(center=(770, y_pos + 20))
                screen.blit(btn_text, text_rect)

    @classmethod
    @override
    def from_dict(cls, data: dict, game_manager: GameManager) -> "Evolver":
        return cls(
            x=data["x"] * GameSettings.TILE_SIZE,
            y=data["y"] * GameSettings.TILE_SIZE,
            game_manager=game_manager,
            sprite_name=data.get("sprite_name", "ow6"),
            facing=data.get("facing", "down") 
        )

    @override
    def to_dict(self) -> dict[str, object]:
        base = super().to_dict()
        base.update({"sprite_name": self.sprite_name, "facing": self.facing_direction})
        return base
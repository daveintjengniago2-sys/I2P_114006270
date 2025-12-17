from __future__ import annotations
import pygame
import math
from typing import override, Any

from .entity import Entity
from src.core import GameManager
from src.core.services import input_manager
from src.utils import GameSettings, PositionCamera, Position
from src.interface.components import Button
from src.sprites import Sprite

class Doctor(Entity):
    interaction_range: float
    facing_direction: str 
    
    # UI State
    show_notification: bool
    show_ui: bool
    current_mode: str 
    
    # Pagination
    current_page: int
    items_per_page: int
    
    # UI Assets
    notification_font: pygame.font.Font
    header_font: pygame.font.Font
    text_font: pygame.font.Font
    quantity_font: pygame.font.Font 
    price_font: pygame.font.Font 
    hp_font: pygame.font.Font   
    
    notification_text: pygame.Surface
    notification_escape_text: pygame.Surface
    
    # Backgrounds & Images
    ui_background: Sprite
    dark_surface: pygame.Surface
    pokemon_border: pygame.Surface 
    
    # Icons
    coin_icon: Sprite       
    coin_icon_small: Sprite 
    
    # Buttons
    close_button: Button
    heal_tab_button: Button 
    shop_tab_button: Button 
    
    # Pagination Buttons
    prev_btn: Button
    next_btn: Button
    
    heal_buttons: list[Button]    
    shop_item_buttons: dict[str, Button] 

    # Shop Data
    items_for_sale: list[str]
    item_prices: dict[str, int]
    item_sprites: dict[str, Sprite]
    
    # Cache
    _sprite_cache: dict[str, Sprite]

    # Settings
    HEAL_COST_PER_HP = 2 

    @override
    def __init__(
        self,
        x: float,
        y: float,
        game_manager: GameManager,
        sprite_name: str = "doctor_npc", 
        facing: str = "down" 
    ) -> None:
        super().__init__(x, y, game_manager, sprite_name=sprite_name)
        
        self.interaction_range = GameSettings.TILE_SIZE * 2.5
        self.facing_direction = facing.lower()
        self.animation.switch(self.facing_direction)

        # UI State
        self.show_notification = False
        self.show_ui = False
        self.current_mode = "heal" 
        self._sprite_cache = {}
        
        # Pagination Init
        self.current_page = 0
        self.items_per_page = 6

        # --- Fonts ---
        self.notification_font = pygame.font.Font("assets/fonts/minecraft.ttf", 24)
        self.header_font = pygame.font.Font("assets/fonts/minecraft.ttf", 32)
        self.text_font = pygame.font.Font("assets/fonts/minecraft.ttf", 18)
        self.quantity_font = pygame.font.Font("assets/fonts/minecraft.ttf", 16)
        self.price_font = pygame.font.Font("assets/fonts/minecraft.ttf", 18)
        self.hp_font = pygame.font.Font("assets/fonts/minecraft.ttf", 10) 

        # Notifications
        self.notification_text = self.notification_font.render("Press SPACE to Interact", True, (255, 255, 255))
        self.notification_escape_text = self.text_font.render("Press ESC to close", True, (255, 255, 255))

        # UI Layout Assets 
        self.ui_background = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 530))
        self.ui_background.update_pos(Position(355, 140)) 

        self.dark_surface = pygame.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))
        
        # Load the Backpack Banner Style
        try:
            self.pokemon_border = pygame.image.load("assets/images/UI/raw/UI_Flat_Banner03a.png").convert_alpha()
            self.pokemon_border = pygame.transform.scale(self.pokemon_border, (200, 60))
        except Exception:
            self.pokemon_border = pygame.Surface((200, 60))
            self.pokemon_border.fill((200, 200, 200))

        
        # UI Icons
        self.coin_icon = Sprite("ingame_ui/coin.png", (20, 20))
        self.coin_icon_small = Sprite("ingame_ui/coin.png", (20, 20))

        # --- UI Buttons ---
        self.close_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png", 
            x=865, y=160, width=40, height=40, 
            on_click=self.close_ui
        )

        # Tabs
        self.heal_tab_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png",
            x=375, y=160, width=120, height=40,
            on_click=lambda: self.set_mode("heal")
        )
        self.shop_tab_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png",
            x=505, y=160, width=120, height=40,
            on_click=lambda: self.set_mode("shop")
        )
        
        # Pagination Buttons
        self.prev_btn = Button(
            "UI/raw/UI_Flat_Button01a_2.png", "UI/raw/UI_Flat_Button02a_2.png",
            x=400, y=615, width=80, height=30,
            on_click=self.prev_page
        )
        self.next_btn = Button(
            "UI/raw/UI_Flat_Button01a_2.png", "UI/raw/UI_Flat_Button02a_2.png",
            x=780, y=615, width=80, height=30,
            on_click=self.next_page
        )

        # --- HEAL MODE BUTTONS ---
        self.heal_buttons = []
        base_y = 230
        for i in range(6):
            btn = Button(
                "UI/button_heal.png", "UI/button_heal_hover.png",
                x=800, y=base_y + (i * 60) + 5, width=50, height=50,
                on_click=lambda idx=i: self.heal_pokemon(idx)
            )
            self.heal_buttons.append(btn)

        # --- SHOP MODE SETUP ---
        self.items_for_sale = ["Potion"]
        self.item_prices = {"Potion": 25}
        
        self.item_sprites = {
            "Potion": Sprite("ingame_ui/potion.png", (40, 40))
        }
        
        self.shop_item_buttons = {
            "Potion": Button(
                "UI/button_shop.png", "UI/button_shop_hover.png", 
                x=400, y=400, width=80, height=80, 
                on_click=lambda: self.buy_item("Potion")
            )
        }

    def set_mode(self, mode: str):
        self.current_mode = mode
        if mode == "heal":
            self.current_page = 0

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1

    def next_page(self):
        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        total_pages = math.ceil(len(monsters) / self.items_per_page)
        
        if self.current_page < total_pages - 1:
            self.current_page += 1

    def _get_pokemon_data(self, pokemon: Any) -> dict:
        if isinstance(pokemon, dict):
            return {
                "name": pokemon.get("name", "Unknown"),
                "level": int(pokemon.get("level", 1)),
                "hp": int(pokemon.get("hp", 0)),
                "max_hp": int(pokemon.get("max_hp", 100)),
                "sprite_path": pokemon.get("sprite_path", ""),
                "is_dict": True,
                "obj": pokemon
            }
        else:
            stats = getattr(pokemon, "stats", {})
            return {
                "name": getattr(pokemon, "name", "Unknown"),
                "level": int(getattr(pokemon, "level", 1)),
                "hp": int(getattr(pokemon, "current_hp", getattr(pokemon, "hp", 0))),
                "max_hp": int(stats.get("hp", getattr(pokemon, "max_hp", 100))),
                "sprite_path": getattr(pokemon, "sprite_path", ""),
                "ui_icon": getattr(pokemon, "ui_icon", None),
                "is_dict": False,
                "obj": pokemon
            }

    def heal_pokemon(self, slot_index: int):
        real_index = (self.current_page * self.items_per_page) + slot_index
        pokemon_list = getattr(self.game_manager.bag, '_monsters_data', [])
        
        if real_index >= len(pokemon_list): return
        
        p_raw = pokemon_list[real_index]
        data = self._get_pokemon_data(p_raw)

        if data["hp"] >= data["max_hp"]: return 

        missing_hp = data["max_hp"] - data["hp"]
        cost = missing_hp * self.HEAL_COST_PER_HP
        
        player_items = getattr(self.game_manager.bag, '_items_data', [])
        coin_item = next((item for item in player_items if item["name"] == "Coins"), None)
        
        current_coins = int(coin_item["count"]) if coin_item else 0

        if current_coins >= cost:
            if coin_item:
                coin_item["count"] = current_coins - cost
            
            if data["is_dict"]:
                p_raw["hp"] = data["max_hp"]
                if "status" in p_raw: p_raw["status"] = "alive"
            else:
                if hasattr(p_raw, "current_hp"): p_raw.current_hp = data["max_hp"]
                if hasattr(p_raw, "status"): p_raw.status = "alive"

            print(f"Healed {data['name']} for {cost} coins. Remaining: {current_coins - cost}")
        else:
            print(f"Not enough coins! Need {cost}, Have {current_coins}")

    def buy_item(self, item_name: str):
        price = self.item_prices.get(item_name, 0)
        player_items = getattr(self.game_manager.bag, '_items_data', [])
        coin_item = next((item for item in player_items if item["name"] == "Coins"), None)
        current_coins = int(coin_item["count"]) if coin_item else 0

        if current_coins >= price:
            if coin_item:
                coin_item["count"] = current_coins - price
            
            target = next((i for i in player_items if i["name"] == item_name), None)
            if target:
                target["count"] += 1
            else:
                target_sprite = "ingame_ui/potion.png" 
                player_items.append({"name": item_name, "count": 1, "sprite_path": target_sprite})
            print(f"Bought {item_name}")

    @override
    def update(self, dt: float) -> None:
        self.animation.update_pos(self.position)
        is_close = self._is_player_close()

        if self.show_ui:
            if not is_close:
                self.close_ui()
            
            self.close_button.update(dt)
            self.heal_tab_button.update(dt)
            self.shop_tab_button.update(dt)

            if input_manager.key_pressed(pygame.K_ESCAPE):
                self.close_ui()
            
            if self.current_mode == "heal":
                pokemon_list = getattr(self.game_manager.bag, '_monsters_data', [])
                total_pages = math.ceil(len(pokemon_list) / self.items_per_page)
                
                # --- PAGINATION LOGIC UPDATE ---
                # Check if there is a previous page
                if self.current_page > 0:
                    self.prev_btn.update(dt)
                
                # Check if there is a next page
                if self.current_page < total_pages - 1:
                    self.next_btn.update(dt)
                # -------------------------------
                
                start_index = self.current_page * self.items_per_page
                current_page_items = pokemon_list[start_index : start_index + self.items_per_page]
                
                for i in range(len(current_page_items)):
                    self.heal_buttons[i].update(dt)
            
            elif self.current_mode == "shop":
                for btn in self.shop_item_buttons.values():
                    btn.update(dt)
            return

        if is_close:
            self.show_notification = True
            if input_manager.key_pressed(pygame.K_SPACE):
                self.show_ui = True
                self.show_notification = False
                self.current_page = 0
        else:
            self.show_notification = False

    def _is_player_close(self) -> bool:
        player = self.game_manager.player
        if not player: return False
        dx, dy = self.position.x - player.position.x, self.position.y - player.position.y
        return (dx*dx + dy*dy) <= (self.interaction_range ** 2)

    def close_ui(self):
        self.show_ui = False
        self.current_mode = "heal" 
        self.current_page = 0

    @override
    def draw(self, screen: pygame.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        
        if self.show_notification and not self.show_ui:
            text_rect = self.notification_text.get_rect(center=(GameSettings.SCREEN_WIDTH // 2, GameSettings.SCREEN_HEIGHT - 100))
            screen.blit(self.notification_text, text_rect)

        if self.show_ui:
            screen.blit(self.dark_surface, (0, 0))
            
            self.ui_background.draw(screen)
            self.close_button.draw(screen)
            
            self.heal_tab_button.draw(screen)
            self.shop_tab_button.draw(screen)

            heal_label = self.quantity_font.render("HEAL", True, (0, 0, 0))
            shop_label = self.quantity_font.render("SHOP", True, (0, 0, 0))
            screen.blit(heal_label, (415, 173))
            screen.blit(shop_label, (540, 173))

            header_text = "POKEMON CENTER" if self.current_mode == "heal" else "PHARMACY"
            header_surf = self.header_font.render(header_text, True, (255, 255, 255))
            screen.blit(header_surf, (380, 210)) 
            
            player_items = getattr(self.game_manager.bag, '_items_data', [])
            coin_item = next((item for item in player_items if item["name"] == "Coins"), None)
            player_coins = int(coin_item["count"]) if coin_item else 0
            
            balance_surf = self.text_font.render(f"Balance: {player_coins}", True, (255, 255, 255))
            screen.blit(balance_surf, (380, 600))
            self.coin_icon.update_pos(Position(380 + balance_surf.get_width() + 5, 597))
            self.coin_icon.draw(screen)

            if self.current_mode == "heal":
                self._draw_heal_interface(screen)
            elif self.current_mode == "shop":
                self._draw_shop_interface(screen)

    def _draw_heal_interface(self, screen: pygame.Surface):
        pokemon_list = getattr(self.game_manager.bag, '_monsters_data', [])
        
        start_index = self.current_page * self.items_per_page
        end_index = start_index + self.items_per_page
        current_page_items = pokemon_list[start_index : end_index]
        
        start_x = 400
        start_y = 230
        
        for i, p_raw in enumerate(current_page_items):
            data = self._get_pokemon_data(p_raw)
            y_pos = start_y + (i * 60)
            
            screen.blit(self.pokemon_border, (start_x, y_pos + 10))
            
            if data.get("ui_icon"):
                screen.blit(data["ui_icon"], (start_x + 5, y_pos))
            elif data["sprite_path"]:
                path = data["sprite_path"]
                if path not in self._sprite_cache:
                    try:
                        self._sprite_cache[path] = Sprite(path, (60, 60))
                    except:
                        self._sprite_cache[path] = self.coin_icon 
                
                sprite = self._sprite_cache[path]
                sprite.update_pos(Position(start_x + 5, y_pos))
                sprite.draw(screen)

            name_surf = self.quantity_font.render(f"{data['name']} Lv{data['level']}", True, (0, 0, 0))
            screen.blit(name_surf, (start_x + 60, y_pos + 15))

            hp_ratio = data["hp"] / data["max_hp"] if data["max_hp"] > 0 else 0
            
            pygame.draw.rect(screen, (255,0,0), (start_x + 60, y_pos + 33, 120, 10))
            pygame.draw.rect(screen, (0,255,0), (start_x + 60, y_pos + 33, int(120 * hp_ratio), 10))
            
            hp_text = self.hp_font.render(f"{data['hp']}/{data['max_hp']}", True, (0,0,0))
            screen.blit(hp_text, (start_x + 100, y_pos + 33))

            if data["hp"] < data["max_hp"]:
                missing_hp = data["max_hp"] - data["hp"]
                cost = missing_hp * self.HEAL_COST_PER_HP
                
                cost_surf = self.text_font.render(f"{cost}", True, (0, 0, 0))
                screen.blit(cost_surf, (745, y_pos + 20))
                
                self.coin_icon_small.update_pos(Position(780, y_pos + 20))
                self.coin_icon_small.draw(screen)

                self.heal_buttons[i].draw(screen)
            else:
                ok_surf = self.text_font.render("Full", True, (0, 100, 0))
                screen.blit(ok_surf, (800, y_pos + 20))
        
        total_pages = math.ceil(len(pokemon_list) / self.items_per_page)
        
        # --- PAGINATION DRAWING UPDATE ---
        if total_pages > 1:
            page_info = self.quantity_font.render(f"Page {self.current_page + 1} / {total_pages}", True, (255, 255, 255))
            screen.blit(page_info, (590, 600))

            # Logic: If we are not on page 0, we must have a Previous page -> Show Prev
            if self.current_page > 0:
                self.prev_btn.draw(screen)
                prev_txt = self.quantity_font.render("Prev", True, (0,0,0))
                screen.blit(prev_txt, (420, 620))

            # Logic: If we are not on the last page, we must have a Next page -> Show Next
            if self.current_page < total_pages - 1:
                self.next_btn.draw(screen)
                next_txt = self.quantity_font.render("Next", True, (0,0,0))
                screen.blit(next_txt, (800, 620))
        # ---------------------------------

    def _draw_shop_interface(self, screen: pygame.Surface):
        player_items = getattr(self.game_manager.bag, '_items_data', [])
        coord_map = {"Potion": 400} 
        base_y = 340 

        for name in self.items_for_sale:
            if name not in coord_map: continue
            base_x = coord_map[name]

            if name in self.shop_item_buttons:
                self.shop_item_buttons[name].draw(screen)
            
            if name in self.item_sprites:
                sprite = self.item_sprites[name]
                sprite.update_pos(Position(base_x + 20, base_y))
                sprite.draw(screen)

            price = self.item_prices[name]
            price_surf = self.price_font.render(str(price), True, (255, 255, 255))
            
            total_w = 20 + 5 + price_surf.get_width() 
            start_x = base_x + (80 - total_w) // 2
            
            self.coin_icon_small.update_pos(Position(start_x, base_y - 30))
            self.coin_icon_small.draw(screen)
            
            screen.blit(price_surf, (start_x + 25, base_y - 30 + (20 - price_surf.get_height()) // 2))

            own_count = next((i["count"] for i in player_items if i["name"] == name), 0)
            own_surf = self.quantity_font.render(f"Own:{own_count}", True, (255, 255, 255))
            screen.blit(own_surf, (base_x + (80 - own_surf.get_width()) // 2, base_y + 160))

    @classmethod
    @override
    def from_dict(cls, data: dict, game_manager: GameManager) -> "Doctor":
        return cls(
            x=data["x"] * GameSettings.TILE_SIZE,
            y=data["y"] * GameSettings.TILE_SIZE,
            game_manager=game_manager,
            sprite_name=data.get("sprite_name", "doctor_npc"),
            facing=data.get("facing", "down") 
        )

    @override
    def to_dict(self) -> dict[str, object]:
        base = super().to_dict()
        base.update({"sprite_name": self.sprite_name, "facing": self.facing_direction})
        return base
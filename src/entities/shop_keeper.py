from __future__ import annotations
import pygame
import math
import random
from typing import override, Any

from .entity import Entity
from src.core import GameManager
from src.core.services import input_manager
from src.utils import GameSettings, PositionCamera, Position
from src.interface.components import Button
from src.sprites import Sprite

class Shop(Entity):
    items_for_sale: list[dict[str, Any]] | list[str]
    interaction_range: float
    facing_direction: str 
    
    # UI State
    show_notification: bool
    show_shop_ui: bool
    shop_mode: str  # "buy" or "sell"
    
    # UI Assets
    notification_font: pygame.font.Font
    notification_shop_font: pygame.font.Font
    notification_text: pygame.Surface
    notification_escape_text: pygame.Surface
    shop_background: Sprite
    dark_surface: pygame.Surface
    close_button: Button
    
    # Tab Buttons
    buy_tab_button: Button
    sell_tab_button: Button

    # Signs / Icons
    coin_sign: Sprite
    coin_icon_small: Sprite # For item prices
    coin_icon_med: Sprite   # For player balance

    item_sprites: dict[str, Sprite]
    item_prices: dict[str, int]
    SELL_MULTIPLIER = 0.5

    @override
    def __init__(
        self,
        x: float,
        y: float,
        game_manager: GameManager,
        items_for_sale: list[dict[str, Any]] | list[str] | None = None,
        sprite_name: str = "ow6",
        facing: str = "down" 
    ) -> None:
        super().__init__(x, y, game_manager, sprite_name=sprite_name)
        
        # Infinite Stock logic
        self.items_for_sale = items_for_sale if items_for_sale else [
            "Potion", "Pokeball", "Strengthening spell", "Defense spell", "Stun spell"
        ]
        
        self.item_prices = {
            "Potion": 25, "Pokeball": 10, "Strengthening spell": 50,
            "Defense spell": 50, "Stun spell": 75
        }
        
        self.interaction_range = GameSettings.TILE_SIZE * 2.5
        self.facing_direction = facing.lower()
        self.animation.switch(self.facing_direction)

        # UI State
        self.show_notification = False
        self.show_shop_ui = False
        self.shop_mode = "buy"

        # Fonts
        self.notification_font = pygame.font.Font("assets/fonts/minecraft.ttf", 24)
        self.notification_shop_font = pygame.font.Font("assets/fonts/minecraft.ttf", 32)
        self.quantity_font = pygame.font.Font("assets/fonts/minecraft.ttf", 16)
        self.price_font = pygame.font.Font("assets/fonts/minecraft.ttf", 18)

        # Notifications
        self.notification_text = self.notification_font.render("Press SPACE to interact", True, (255, 255, 255))
        self.notification_escape_text = self.quantity_font.render("Press ESC to close", True, (255, 255, 255))

        # UI Layout Assets
        self.shop_background = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 500))
        self.shop_background.update_pos(Position(355, 140)) 

        self.dark_surface = pygame.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))

        # Coin sprites (using path from game0.json: "ingame_ui/coin.png")
        self.coin_sign = Sprite("ingame_ui/coin.png", (GameSettings.TILE_SIZE // 2, GameSettings.TILE_SIZE // 2))
        self.coin_sign.update_pos(Position(x + GameSettings.TILE_SIZE // 4, y - GameSettings.TILE_SIZE // 2))
        
        # Icons for UI
        self.coin_icon_small = Sprite("ingame_ui/coin.png", (20, 20))
        self.coin_icon_med = Sprite("ingame_ui/coin.png", (24, 24))

        # --- UI Buttons ---
        self.close_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png", 
            x=865, y=160, width=40, height=40, 
            on_click=self.close_shop
        )

        self.buy_tab_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png",
            x=375, y=160, width=120, height=40,
            on_click=lambda: self.set_mode("buy")
        )
        self.sell_tab_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png",
            x=505, y=160, width=120, height=40,
            on_click=lambda: self.set_mode("sell")
        )

        self.shop_buttons = {
            "Potion": Button("UI/button_shop.png", "UI/button_shop_hover.png", x=400, y=400, width=80, height=80, on_click=lambda: self.handle_action("Potion")),
            "Pokeball": Button("UI/button_shop.png", "UI/button_shop_hover.png", x=500, y=400, width=80, height=80, on_click=lambda: self.handle_action("Pokeball")),
            "Strengthening spell": Button("UI/button_shop.png", "UI/button_shop_hover.png", x=600, y=400, width=80, height=80, on_click=lambda: self.handle_action("Strengthening spell")),
            "Defense spell": Button("UI/button_shop.png", "UI/button_shop_hover.png", x=700, y=400, width=80, height=80, on_click=lambda: self.handle_action("Defense spell")),
            "Stun spell": Button("UI/button_shop.png", "UI/button_shop_hover.png", x=800, y=400, width=80, height=80, on_click=lambda: self.handle_action("Stun spell"))
        }

        # Sprite Assets
        self.item_assets_map = {
            "Potion": "ingame_ui/potion.png", "Pokeball": "ingame_ui/ball.png",
            "Strengthening spell": "ingame_ui/options5.png", "Defense spell": "ingame_ui/options6.png",
            "Stun spell": "ingame_ui/baricon7.png"
        }
        self.item_sprites = {name: Sprite(path, (40, 40)) for name, path in self.item_assets_map.items()}

    def set_mode(self, mode: str):
        self.shop_mode = mode

    def handle_action(self, item_name: str):
        if self.shop_mode == "buy":
            self.buy_item(item_name)
        else:
            self.sell_item(item_name)

    def buy_item(self, item_name: str):
        price = self.item_prices.get(item_name, 0)
        player_items = getattr(self.game_manager.bag, '_items_data', [])
        coin_item = next((item for item in player_items if item["name"] == "Coins"), None)
        current_coins = coin_item["count"] if coin_item else 0

        if current_coins >= price:
            if coin_item: coin_item["count"] -= price
            target = next((i for i in player_items if i["name"] == item_name), None)
            if target:
                target["count"] += 1
            else:
                player_items.append({"name": item_name, "count": 1, "sprite_path": self.item_assets_map[item_name]})

    def sell_item(self, item_name: str):
        player_items = getattr(self.game_manager.bag, '_items_data', [])
        target = next((i for i in player_items if i["name"] == item_name), None)

        if target and target["count"] > 0:
            sell_price = math.floor(self.item_prices[item_name] * self.SELL_MULTIPLIER)
            target["count"] -= 1
            coin_item = next((i for i in player_items if i["name"] == "Coins"), None)
            if coin_item: coin_item["count"] += sell_price

    @override
    def update(self, dt: float) -> None:
        self.animation.update_pos(self.position)
        
        is_close = self._is_player_close()

        if self.show_shop_ui:
            # Auto-close if the player walks away
            if not is_close:
                self.close_shop()
            
            self.close_button.update(dt)
            self.buy_tab_button.update(dt)
            self.sell_tab_button.update(dt)
            for btn in self.shop_buttons.values():
                btn.update(dt)
            if input_manager.key_pressed(pygame.K_ESCAPE):
                self.close_shop()
            return

        if is_close:
            self.show_notification = True
            if input_manager.key_pressed(pygame.K_SPACE):
                self.show_shop_ui = True
                self.show_notification = False
        else:
            self.show_notification = False

    def _is_player_close(self) -> bool:
        player = self.game_manager.player
        if not player: return False
        dx, dy = self.position.x - player.position.x, self.position.y - player.position.y
        return (dx*dx + dy*dy) <= (self.interaction_range ** 2)

    def close_shop(self):
        self.show_shop_ui = False

    @override
    def draw(self, screen: pygame.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        
        if self.show_notification and not self.show_shop_ui:
            self.coin_sign.draw(screen, camera)
            text_rect = self.notification_text.get_rect(center=(GameSettings.SCREEN_WIDTH // 2, GameSettings.SCREEN_HEIGHT - 100))
            screen.blit(self.notification_text, text_rect)

        if self.show_shop_ui:
            screen.blit(self.dark_surface, (0, 0))
            
            # Draw Background and Buttons
            self.shop_background.draw(screen)
            self.close_button.draw(screen)
            self.buy_tab_button.draw(screen)
            self.sell_tab_button.draw(screen)

            # Static Black Labels for tabs
            buy_label = self.quantity_font.render("BUY", True, (0, 0, 0))
            sell_label = self.quantity_font.render("SELL", True, (0, 0, 0))
            screen.blit(buy_label, (415, 173))
            screen.blit(sell_label, (540, 173))

            # Header
            header_surf = self.notification_shop_font.render(f"MERCHANT - {self.shop_mode.upper()}", True, (255, 255, 255))
            screen.blit(header_surf, (380, 220)) 
            screen.blit(self.notification_escape_text, (380, 595))

            # --- Player Balance Display (Icon + Count) ---
            player_items = getattr(self.game_manager.bag, '_items_data', [])
            coin_item = next((i for i in player_items if i["name"] == "Coins"), None)
            player_coins = coin_item["count"] if coin_item else 0
            
            # Draw coin icon beside balance count
            self.coin_icon_med.update_pos(Position(380, 560))
            self.coin_icon_med.draw(screen)
            
            # Draw count value next to icon
            gold_val_surf = self.quantity_font.render(str(player_coins), True, (255, 255, 255))
            screen.blit(gold_val_surf, (410, 560 + (24 - gold_val_surf.get_height()) // 2))

            coord_map = {"Potion": 400, "Pokeball": 500, "Strengthening spell": 600, "Defense spell": 700, "Stun spell": 800}
            base_y = 340

            for item in self.items_for_sale:
                name = item["name"] if isinstance(item, dict) else item
                if name not in coord_map: continue
                base_x = coord_map[name]

                if name in self.shop_buttons: self.shop_buttons[name].draw(screen)
                
                if name in self.item_sprites:
                    sprite = self.item_sprites[name]
                    sprite.update_pos(Position(base_x + 20, base_y))
                    sprite.draw(screen)

                # --- Price Label with Coin Icon ---
                price = self.item_prices[name] if self.shop_mode == "buy" else math.floor(self.item_prices[name] * self.SELL_MULTIPLIER)
                price_text = str(price)
                price_surf = self.price_font.render(price_text, True, (255, 255, 255))
                
                # Center both icon and text above button
                total_w = 20 + 5 + price_surf.get_width() # icon width + spacing + text width
                start_x = base_x + (80 - total_w) // 2
                
                self.coin_icon_small.update_pos(Position(start_x, base_y - 30))
                self.coin_icon_small.draw(screen)
                
                screen.blit(price_surf, (start_x + 25, base_y - 30 + (20 - price_surf.get_height()) // 2))

                # Inventory Count
                own_count = next((i["count"] for i in player_items if i["name"] == name), 0)
                own_surf = self.quantity_font.render(f"Own:{own_count}", True, (255, 255, 255))
                screen.blit(own_surf, (base_x + (80 - own_surf.get_width()) // 2, base_y + 150))

    @classmethod
    @override
    def from_dict(cls, data: dict, game_manager: GameManager) -> "Shop":
        return cls(
            x=data["x"] * GameSettings.TILE_SIZE,
            y=data["y"] * GameSettings.TILE_SIZE,
            game_manager=game_manager,
            items_for_sale=data.get("items"),
            sprite_name=data.get("sprite_name", "ow5"),
            facing=data.get("facing", "down") 
        )

    @override
    def to_dict(self) -> dict[str, object]:
        base = super().to_dict()
        base.update({"items": self.items_for_sale, "sprite_name": self.sprite_name, "facing": self.facing_direction})
        return base
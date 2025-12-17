from __future__ import annotations
import pygame
import random
from typing import override, Any

from .entity import Entity
from src.core import GameManager
from src.core.services import input_manager
from src.utils import GameSettings, PositionCamera, Position
from src.interface.components import Button
from src.interface.components.timer import ShopTimer
from src.sprites import Sprite

class ShopKeeper (Entity):
    items_for_sale: list[dict[str, Any]] | list[str]
    interaction_range: float
    facing_direction: str 
    
    # UI State
    show_notification: bool
    show_shop_ui: bool
    
    # UI Assets
    notification_font: pygame.font.Font
    notification_shop_font: pygame.font.Font
    notification_text: pygame.Surface
    notification_escape_text: pygame.Surface
    shop_background: Sprite
    dark_surface: pygame.Surface
    close_button: Button

    # Signs
    coin_sign: Sprite
    coin_icon_small: Sprite
    coin_icon_med: Sprite

    item_sprites: dict[str, Sprite]
    item_prices: dict[str, int]
    
    # Timer
    restock_timer: float
    shop_timer_ui: ShopTimer

    @override
    def __init__(
        self,
        x: float,
        y: float,
        game_manager: GameManager,
        items_for_sale: list[dict[str, Any]] | list[str] | None = None,
        sprite_name: str = "ow5",
        facing: str = "down" 
    ) -> None:
        super().__init__(x, y, game_manager, sprite_name=sprite_name)
        
        # --- Items Setup ---
        raw_items = items_for_sale if items_for_sale else [
            {"name": "Potion", "count": 5}, 
            {"name": "Pokeball", "count": 5}
        ]
        
        self.items_for_sale = []
        for item in raw_items:
            if isinstance(item, str):
                self.items_for_sale.append({"name": item, "count": random.randint(5, 10)})
            elif isinstance(item, dict):
                if "count" not in item:
                    item["count"] = random.randint(5, 10)
                self.items_for_sale.append(item)

        self.item_prices = {
            "Potion": 25,
            "Pokeball": 10
        }
        
        self.interaction_range = GameSettings.TILE_SIZE * 1.5  # Increased slightly to prevent accidental closing
        self.facing_direction = facing.lower() 
        self.animation.switch(self.facing_direction)

        # Timer setup
        self.restock_timer = 300.0

        # --- UI Initialization ---
        self.show_notification = False
        self.show_shop_ui = False

        # Fonts
        self.notification_font = pygame.font.Font("assets/fonts/minecraft.ttf", 24)
        self.notification_shop_font = pygame.font.Font("assets/fonts/minecraft.ttf", 36)
        self.quantity_font = pygame.font.Font("assets/fonts/minecraft.ttf", 20)
        self.price_font = pygame.font.Font("assets/fonts/minecraft.ttf", 18)
        self.notification_escape_font = pygame.font.Font("assets/fonts/minecraft.ttf", 18)

        # Text Surfaces
        self.notification_text = self.notification_font.render("Press SPACE to interact", True, (255, 255, 255))
        self.notification_escape_text = self.notification_escape_font.render("Press ESC to close", True, (255, 255, 255))

        # Backgrounds
        self.shop_background = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 400))
        self.shop_background.update_pos(Position(355, 150)) 
        self.dark_surface = pygame.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))

        # Icons
        self.coin_sign = Sprite("ingame_ui/coin.png", (GameSettings.TILE_SIZE // 2, GameSettings.TILE_SIZE // 2))
        self.coin_sign.update_pos(Position(x + GameSettings.TILE_SIZE // 4, y - GameSettings.TILE_SIZE // 2))
        
        self.coin_icon_small = Sprite("ingame_ui/coin.png", (20, 20))
        self.coin_icon_med = Sprite("ingame_ui/coin.png", (30, 30))

        # Buttons
        self.close_button = Button("UI/button_x.png", "UI/button_x_hover.png", x=865, y=170, width=40, height=40, on_click=self.close_shop)
        self.shop_timer_ui = ShopTimer(x=680, y=180, font_path="assets/fonts/minecraft.ttf") 

        self.shop_button_pokeball = Button("UI/button_shop.png", "UI/button_shop_hover.png", x=700, y=380, width=80, height=80, on_click=lambda: self.buy_item("Pokeball"))
        self.shop_button_potions = Button("UI/button_shop.png", "UI/button_shop_hover.png", x=500, y=380, width=80, height=80, on_click=lambda: self.buy_item("Potion"))

        # Load Item Sprites
        self.item_assets_map = {"Potion": "ingame_ui/potion.png", "Pokeball": "ingame_ui/ball.png"}
        self.item_sprites = {}
        for item in self.items_for_sale:
            name = item["name"]
            if name in self.item_assets_map:
                self.item_sprites[name] = Sprite(self.item_assets_map[name], (40, 40))

    def buy_item(self, item_name: str):
        price = self.item_prices.get(item_name, 0)
        shop_item = next((item for item in self.items_for_sale if item["name"] == item_name), None)
        
        if not shop_item or shop_item["count"] <= 0: return

        player_items = getattr(self.game_manager.bag, '_items_data', [])
        coin_item = next((item for item in player_items if item["name"] == "Coins"), None)
        current_coins = coin_item["count"] if coin_item else 0

        if current_coins < price: return

        if coin_item: coin_item["count"] -= price
        shop_item["count"] -= 1

        player_target_item = next((item for item in player_items if item["name"] == item_name), None)
        if player_target_item:
            player_target_item["count"] += 1
        else:
            player_items.append({"name": item_name, "count": 1, "sprite_path": self.item_assets_map.get(item_name, "")})

    def restock_items(self):
        for item in self.items_for_sale:
            item["count"] = random.randint(5, 10)

    @override
    def update(self, dt: float) -> None:
        self.animation.update_pos(self.position)
        
        self.restock_timer -= dt
        if self.restock_timer <= 0:
            self.restock_items()
            self.restock_timer = 300.0
        
        # --- AUTO CLOSE LOGIC ---
        # If shop is open but player walked away, close it immediately
        if self.show_shop_ui and not self._is_player_close():
            self.close_shop()
            return

        if self.show_shop_ui:
            self.close_button.update(dt)
            self.shop_button_pokeball.update(dt)
            self.shop_button_potions.update(dt)
            if input_manager.key_pressed(pygame.K_ESCAPE):
                self.close_shop()
            return

        if self._is_player_close():
            self.show_notification = True
            if input_manager.key_pressed(pygame.K_SPACE):
                self.open_shop_ui()
        else:
            self.show_notification = False

    def _is_player_close(self) -> bool:
        player = self.game_manager.player
        if not player: return False
        
        dx = self.position.x - player.position.x
        dy = self.position.y - player.position.y
        dist_sq = dx*dx + dy*dy
        
        return dist_sq <= (self.interaction_range ** 2)

    def open_shop_ui(self):
        self.show_shop_ui = True
        self.show_notification = False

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
            self.shop_background.draw(screen)
            
            title_surf = self.notification_shop_font.render("SHOP", True, (255, 255, 255))
            screen.blit(title_surf, (380, 180))
            
            self.shop_timer_ui.draw(screen, self.restock_timer)
            screen.blit(self.notification_escape_text, (380, 510))

            self.close_button.draw(screen)
            self.shop_button_pokeball.draw(screen)
            self.shop_button_potions.draw(screen)

            player_items = getattr(self.game_manager.bag, '_items_data', [])
            coin_item = next((item for item in player_items if item["name"] == "Coins"), None)
            player_coins = coin_item["count"] if coin_item else 0
            
            # Balance Icon
            self.coin_icon_med.update_pos(Position(380, 470))
            self.coin_icon_med.draw(screen)
            coins_text = self.quantity_font.render(f": {player_coins}", True, (255, 255, 255)) 
            screen.blit(coins_text, (420, 480))

            # Items
            for item in self.items_for_sale:
                name = item["name"]
                count = item["count"]

                if name == "Potion": base_x, base_y = 500, 280
                elif name == "Pokeball": base_x, base_y = 700, 280
                else: continue 

                if name in self.item_sprites:
                    sprite = self.item_sprites[name]
                    sprite.update_pos(Position(base_x + 20, base_y + 10))
                    sprite.draw(screen)

                qty_surf = self.quantity_font.render(f"x{count}", True, (255, 255, 255))
                screen.blit(qty_surf, (base_x + (80 - qty_surf.get_width()) // 2, base_y + 55))

                # Price Icon
                price = self.item_prices.get(name, 0)
                price_surf = self.price_font.render(str(price), True, (255, 255, 255))
                
                icon_x, icon_y = base_x + 85, base_y + 30
                self.coin_icon_small.update_pos(Position(icon_x, icon_y))
                self.coin_icon_small.draw(screen)
                screen.blit(price_surf, (icon_x + 25, icon_y + (20 - price_surf.get_height()) // 2))

    @classmethod
    @override
    def from_dict(cls, data: dict, game_manager: GameManager) -> "ShopKeeper":
        items_data = data.get("items", [{"name": "Potion", "count": 10}, {"name": "Pokeball", "count": 10}])
        return cls(x=data["x"] * GameSettings.TILE_SIZE, y=data["y"] * GameSettings.TILE_SIZE, game_manager=game_manager, items_for_sale=items_data, sprite_name=data.get("sprite_name", "ow5"), facing=data.get("facing", "down"))

    @override
    def to_dict(self) -> dict[str, object]:
        base: dict[str, object] = super().to_dict()
        base["items"] = self.items_for_sale
        base["sprite_name"] = self.sprite_name
        base["facing"] = self.facing_direction 
        return base
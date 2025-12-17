import pygame as pg
import math
from typing import override

from src.interface.components import Button
from src.scenes.scene import Scene
from src.utils import GameSettings, Position, Logger
from src.core.services import scene_manager, input_manager
from src.core.managers import GameManager
from src.sprites import Sprite

class BackpackScene(Scene):
    game_manager: GameManager
  
    def __init__(self, game_manager: GameManager):
        super().__init__()
        self.game_manager = game_manager
    
        # Fonts
        self.font = pg.font.Font("assets/fonts/minecraft.ttf", 18)
        self.hp_font = pg.font.Font("assets/fonts/minecraft.ttf", 10)
        self.bag_font = pg.font.Font("assets/fonts/minecraft.ttf", 30)
        self.btn_font = pg.font.Font("assets/fonts/minecraft.ttf", 14)
        self.detail_font = pg.font.Font("assets/fonts/minecraft.ttf", 22)

        self.bag_text = self.bag_font.render("BAG", True, (255, 255, 255))
        self.bag_text_pos = (380, 180)

        # --- Notification Icon (New) ---
        try:
            # Load the uploaded exclamation image
            self.notify_icon = pg.image.load("assets/images/exclamation.png").convert_alpha()
            # Scale it to a small icon size
            self.notify_icon = pg.transform.scale(self.notify_icon, (30, 30))
        except Exception as e:
            print(f"Error loading exclamation.png: {e}")
            self.notify_icon = None

        # Overlay flag
        self.show_backpack = False
        
        # Selected Pokemon (for detail view)
        self.selected_pokemon = None

        # Backpack background
        self.backpack_background = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 500))
        self.backpack_background.update_pos(Position(355, 145))

        # Dark overlay
        self.dark_surface = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))

        # Close button
        self.x_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            x=865, y=170, width=40, height=40,
            on_click=self.button_x_close
        )
        
        # Detail View Back Button
        self.back_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png",
            x=590, y=550, width=100, height=40,
            on_click=self.close_details
        )
        
        self.current_page = 0
        self.items_per_page = 6
        
        # --- Pagination Buttons ---
        btn_y = 580
        self.prev_btn = Button(
            "UI/raw/UI_Flat_Button01a_2.png", "UI/raw/UI_Flat_Button02a_2.png",
            x=400, y=btn_y, width=100, height=40,
            on_click=self.prev_page
        )
        self.next_btn = Button(
            "UI/raw/UI_Flat_Button01a_2.png", "UI/raw/UI_Flat_Button02a_2.png",
            x=780, y=btn_y, width=100, height=40,
            on_click=self.next_page
        )

    def prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1

    def next_page(self):
        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        total_pages = math.ceil(len(monsters) / self.items_per_page)
        
        if self.current_page < total_pages - 1:
            self.current_page += 1

    def open_backpack(self):
        self.show_backpack = True
        self.current_page = 0 
        self.selected_pokemon = None # Reset selection

    def button_x_close(self):
        self.show_backpack = False
        self.selected_pokemon = None

    def close_details(self):
        self.selected_pokemon = None

    def toggle_backpack(self):
        if self.show_backpack:
            self.button_x_close()
        else:
            self.open_backpack()

    @override
    def update(self, dt: float):
        if not self.show_backpack:
            return

        self.x_button.update(dt)

        # --- DETAIL VIEW LOGIC ---
        if self.selected_pokemon:
            self.back_button.update(dt)
            if input_manager.key_pressed(pg.K_ESCAPE):
                self.selected_pokemon = None
            return # Skip list update if viewing details

        # --- LIST VIEW LOGIC ---
        # Handle 'B' key or Escape to close
        if input_manager.key_pressed(pg.K_ESCAPE):
            self.show_backpack = False
            
        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        total_pages = math.ceil(len(monsters) / self.items_per_page)
        
        # --- PAGINATION LOGIC UPDATE ---
        # Only update Prev if not on first page
        if self.current_page > 0:
            self.prev_btn.update(dt)
            
        # Only update Next if not on last page
        if self.current_page < total_pages - 1:
            self.next_btn.update(dt)
        # -------------------------------

        # CHECK CLICK ON POKEMON LIST
        if pg.mouse.get_pressed()[0]: # Left click
            mouse_pos = pg.mouse.get_pos()
            
            start_index = self.current_page * self.items_per_page
            end_index = start_index + self.items_per_page
            current_monsters = monsters[start_index:end_index]
            
            panel_x, panel_y = 380, 220
            
            for i, pkmn in enumerate(current_monsters):
                y = panel_y + i * 60
                # Define the clickable area for the pokemon card
                card_rect = pg.Rect(panel_x, y + 10, 200, 60)
                
                if card_rect.collidepoint(mouse_pos) and input_manager.mouse_released:
                    self.selected_pokemon = pkmn
                    Logger.info(f"Selected Pokemon: {pkmn['name']}")

    @override
    def draw(self, screen: pg.Surface):
        if not self.show_backpack:
            return

        screen.blit(self.dark_surface, (0, 0))
        self.backpack_background.draw(screen)
        self.x_button.draw(screen)
        screen.blit(self.bag_text, self.bag_text_pos)
        
        # If a Pokemon is selected, draw detail view instead of the list
        if self.selected_pokemon:
            self.draw_details(screen)
        else:
            self.draw_list(screen)

    def draw_details(self, screen: pg.Surface):
        """Draws the detailed status view with XP bar and Evolution Status."""
        pkmn = self.selected_pokemon
        center_x = 640
        start_y = 230
        
        # 1. Sprite (Larger)
        try:
            # We reuse the sprite path but scale it up
            sprite = Sprite(pkmn["sprite_path"], (100, 100))
            sprite.update_pos(Position(center_x - 50, start_y))
            sprite.draw(screen)
        except:
            pass
            
        # 2. Basic Info
        name_text = self.detail_font.render(f"{pkmn['name']}", True, (0,0,0))
        screen.blit(name_text, (center_x - name_text.get_width()//2, start_y + 110))
        
        lvl_text = self.font.render(f"Level: {pkmn['level']}", True, (50,50,50))
        screen.blit(lvl_text, (center_x - 80, start_y + 150))
        
        type_str = pkmn.get('element_type', 'Normal').capitalize()
        type_text = self.font.render(f"Type: {type_str}", True, (50,50,50))
        screen.blit(type_text, (center_x + 20, start_y + 150))

        # 3. HP Bar
        bar_x = center_x - 100
        bar_y = start_y + 190
        bar_w = 200
        bar_h = 15
        
        hp = pkmn.get('hp', 0)
        max_hp = pkmn.get('max_hp', 100)
        hp_ratio = hp / max_hp if max_hp > 0 else 0
        
        # Draw Label
        screen.blit(self.font.render("HP:", True, (0,0,0)), (bar_x, bar_y - 20))
        # Draw Bar Background
        pg.draw.rect(screen, (200, 200, 200), (bar_x, bar_y, bar_w, bar_h))
        # Draw HP Fill (Green)
        pg.draw.rect(screen, (0, 200, 0), (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))
        # Draw Border
        pg.draw.rect(screen, (0, 0, 0), (bar_x, bar_y, bar_w, bar_h), 2)
        # Draw Text
        hp_text = self.hp_font.render(f"{hp}/{max_hp}", True, (255,255,255))
        screen.blit(hp_text, (bar_x + bar_w//2 - hp_text.get_width()//2, bar_y + 2))

        # 4. XP Bar
        xp_y = bar_y + 50
        
        # Get XP data
        current_xp = pkmn.get('xp', 0)
        
        # Calculate Max XP based on Level * 10
        level = pkmn.get('level', 1)
        needed_xp = level * 10
        
        xp_ratio = current_xp / needed_xp if needed_xp > 0 else 0
        
        # Draw Label
        screen.blit(self.font.render("XP:", True, (0,0,0)), (bar_x, xp_y - 20))
        # Draw Bar Background
        pg.draw.rect(screen, (200, 200, 200), (bar_x, xp_y, bar_w, bar_h))
        # Draw XP Fill (Blue)
        pg.draw.rect(screen, (0, 150, 255), (bar_x, xp_y, int(bar_w * xp_ratio), bar_h))
        # Draw Border
        pg.draw.rect(screen, (0, 0, 0), (bar_x, xp_y, bar_w, bar_h), 2)
        # Draw Text
        xp_text = self.hp_font.render(f"{current_xp}/{needed_xp}", True, (255,255,255))
        screen.blit(xp_text, (bar_x + bar_w//2 - xp_text.get_width()//2, xp_y + 2))

        # 5. Evolution Status
        status_y = xp_y + 40
        is_ready = pkmn.get('ready_to_evolve', False)
        
        if is_ready:
            status_color = (0, 180, 0) # Green
            status_str = "Status: Ready to Evolve!"
        else:
            status_color = (100, 100, 100) # Grey
            status_str = "Status: Not Ready"
            
        status_surf = self.font.render(status_str, True, status_color)
        screen.blit(status_surf, (center_x - status_surf.get_width() // 2, status_y))

        # 6. Back Button
        self.back_button.draw(screen)
        screen.blit(self.btn_font.render("Back", True, (0,0,0)), (625, 562))

    def draw_list(self, screen: pg.Surface):
        """Draws the standard backpack list with evolution notifications."""
        
        # --- 1. Get Monster Data ---
        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        
        # --- 2. Calculate Page Slice ---
        start_index = self.current_page * self.items_per_page
        end_index = start_index + self.items_per_page
        current_monsters = monsters[start_index:end_index]

        panel_x, panel_y = 380, 220
        
        # --- 3. Draw Monsters (Page Sliced) ---
        for i, pkmn in enumerate(current_monsters):
            y = panel_y + i * (60)
            
            # Draw background
            pokemon_border = pg.image.load("assets/images/UI/raw/UI_Flat_Banner03a.png").convert_alpha()
            pokemon_border = pg.transform.scale(pokemon_border,(200,60))
            screen.blit(pokemon_border,(panel_x, y + 10))

            # Draw sprite
            try:
                sprite = Sprite(pkmn["sprite_path"], (60,60))
                sprite.update_pos(Position(panel_x + 5, y))
                sprite.draw(screen)
            except Exception:
                pass

            # Draw name and level
            name_surf = self.font.render(f"{pkmn['name']} Lv{pkmn['level']}", True, (0,0,0))
            screen.blit(name_surf, (panel_x + 60, y +15))

            # Draw HP bar
            hp_ratio = pkmn["hp"] / pkmn["max_hp"]
            pg.draw.rect(screen, (255,0,0), (panel_x + 60, y + 33, 120, 10))
            pg.draw.rect(screen, (0,255,0), (panel_x + 60, y + 33, int(120 * hp_ratio), 10))
            hp_left = self.hp_font.render(f"{pkmn['hp']}/{pkmn['max_hp']}", True, (0,0,0))
            screen.blit(hp_left, (panel_x + 100, y +33))
            
            # --- NOTIFICATION LOGIC ---
            # Check if the pokemon is ready to evolve
            if pkmn.get('ready_to_evolve', False):
                # Ensure the icon is loaded (Lazy load if not in __init__)
                if not hasattr(self, 'notify_icon'):
                    try:
                        self.notify_icon = pg.image.load("assets/images/exclamation.png").convert_alpha()
                        self.notify_icon = pg.transform.scale(self.notify_icon, (30, 30))
                    except Exception:
                        self.notify_icon = None

                # Draw the icon if it exists
                if self.notify_icon:
                    # Position: Top right corner of the banner
                    icon_x = panel_x + 175
                    icon_y = y + 5
                    screen.blit(self.notify_icon, (icon_x, icon_y))
            
        # --- 4. Draw Items (Right side) ---
        item_panel_x, item_panel_y = 600, 220
        items = getattr(self.game_manager.bag, '_items_data', [])
        
        for i, item in enumerate(items):
            y = item_panel_y + i * (60)

            try:
                sprite = Sprite(item["sprite_path"], (40,40))
                sprite.update_pos(Position(item_panel_x + 10, y +10))
                sprite.draw(screen)
            except Exception:
                pass

            name_surf = self.font.render(f"{item['name']} x{item['count']}", True, (0,0,0))
            screen.blit(name_surf, (item_panel_x + 100, y +20))
            
        # --- 5. Draw Pagination Buttons ---
        total_pages = math.ceil(len(monsters) / self.items_per_page)
        
        if total_pages > 1:
            page_info = f"Page {self.current_page + 1} / {total_pages}"
            info_surf = self.font.render(page_info, True, (255, 255, 255))
            screen.blit(info_surf, (590, 590))

            # Check if there is a previous page (not on page 0)
            if self.current_page > 0:
                self.prev_btn.draw(screen)
                screen.blit(self.btn_font.render("Prev", True, (0,0,0)), (435, 592))

            # Check if there is a next page (not on last page)
            if self.current_page < total_pages - 1:
                self.next_btn.draw(screen)
                screen.blit(self.btn_font.render("Next", True, (0,0,0)), (815, 592))
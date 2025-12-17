import pygame as pg
from typing import override

from src.interface.components import Button
from src.scenes.scene import Scene
from src.core import GameManager, OnlineManager
from src.utils import Logger, PositionCamera, GameSettings, Position
from src.core.services import sound_manager, scene_manager, input_manager
from src.sprites import Sprite
from src.scenes.setting_scene import Slider, Mutebox
from src.scenes.backpack_scene import BackpackScene
from src.scenes.nav_scene import Nav_scene
from src.interface.components.mini_map import Minimap 
from src.entities.entity import Entity # Import Entity to handle animations

class GameScene(Scene):
    game_manager: GameManager
    online_manager: OnlineManager | None
    # Changed from Sprite to a dictionary of Entities to track animation states
    remote_players: dict[str, Entity] 

    def __init__(self):
        super().__init__()
        # Game Manager
        manager = GameManager.load("saves/game0.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager

        # Online Manager
        self.online_manager = OnlineManager() if GameSettings.IS_ONLINE else None
        
        # Initialize dictionary to track online player entities
        self.remote_players = {}

        # Overlay flags
        self.show_overlay = False

        # Overlay text
        self.overlay_font_above = pg.font.Font("assets/fonts/minecraft.ttf", 36)
        self.overlay_text_above = self.overlay_font_above.render("SETTINGS", True, (255, 255, 255))
        self.overlay_text_pos_above = (380, 180)

        self.overlay_font_below = pg.font.Font("assets/fonts/minecraft.ttf", 18)
        self.overlay_text_below = self.overlay_font_below.render("Press ESC to close", True, (255, 255, 255))
        self.overlay_text_pos_below = (380, 510)
        
        # Earth picture
        self.earth_pic = Sprite("UI/earth.png",(30,30))

        # Overlay Buttons
        self.save_button = Button("UI/button_save.png", "UI/button_save_hover.png", x=380, y=380, width=80, height=80,on_click=self.save_game)
        self.load_button = Button("UI/button_load.png", "UI/button_load_hover.png", x=470, y=380, width=80, height=80,on_click=self.load_game)
        self.button_back = Button("UI/button_back.png", "UI/button_back_hover.png", x=560, y=380, width=80, height=80, on_click=self.close_overlay)
        self.x_button = Button("UI/button_x.png", "UI/button_x_hover.png", x=865, y=170, width=40, height=40, on_click=self.button_x_close)

        # Overlay background
        self.setting_backgroud = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 400))
        self.setting_backgroud.update_pos(Position(355, 150))

        # Dark overlay
        self.dark_surface = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))
        # UI Buttons
        self.setting_button = Button(
            "UI/button_setting.png", "UI/button_setting_hover.png",
            x=1200, y=20, width=48, height=48, on_click=self.open_overlay
        )
       
        # Backpack
        self.backpack_scene = BackpackScene(self.game_manager)
        self.nav_scene =Nav_scene(self.game_manager)
        self.bag_button = Button(
            "UI/button_backpack.png", "UI/button_backpack_hover.png",
            x=1125, y=20, width=50, height=48,
            on_click=self.open_backpack 
        )
        self.nav_button = Button(
            "UI/raw/UI_Flat_Button02a_3.png" , "UI/raw/UI_Flat_Button02a_1.png",
            x=1050, y=20, width=50, height=48,
            on_click=self.open_nav
        )

        # Notification Icon
        try:
            self.notify_icon = pg.image.load("assets/images/exclamation.png").convert_alpha()
            self.notify_icon = pg.transform.scale(self.notify_icon, (25, 25))
        except Exception as e:
            Logger.error(f"Error loading exclamation.png: {e}")
            self.notify_icon = None
    
        # Audio Controls 
        self.slider_volume = Slider(400, 300, 240, value=0.5)
        self.checkbox_mute = Mutebox(400, 250, "Mute Audio", checked=False)
        self.saved_volume = 0.5
        self.was_muted = False
        self.prev_mouse_pressed = pg.mouse.get_pressed()

        # TELEPORT NOTIFICATION SETUP
        self.notification_font = pg.font.Font("assets/fonts/minecraft.ttf", 24)
        self.notification_text = self.notification_font.render("Press SPACE to interact", True, (255, 255, 255))
        self.show_notification = False
        
        # MINIMAP SETUP
        self.minimap = None
        if self.game_manager.current_map:
            self.minimap = Minimap(
                map_obj=self.game_manager.current_map,
                pos=(20, 20),      
                scale_factor=0.08  
            )

    # FUNCTIONS 

    def open_overlay(self):
        self.show_overlay = True
        self.backpack_scene.show_backpack = False
        self.nav_scene.show_nav = False
        current_volume = GameSettings.AUDIO_VOLUME
        self.slider_volume.value = current_volume
        self.slider_volume.handle_x = int(self.slider_volume.x + self.slider_volume.width * current_volume)
        self.checkbox_mute.checked = (current_volume == 0)
        self.saved_volume = current_volume
        self.was_muted = (current_volume == 0)

    def open_backpack(self):
        self.show_overlay = False
        self.backpack_scene.show_backpack = True
        self.nav_scene.show_nav = False
        
    def open_nav(self):
        self.show_overlay = False   
        self.backpack_scene.show_backpack = False 
        self.nav_scene.create_buttons()   
        self.nav_scene.show_nav = True        

    def close_overlay(self):
        scene_manager.change_scene("menu")

    def button_x_close(self):
        self.show_overlay = False

    def save_game(self):
        try:
            self.game_manager.save("saves/game0.json")
            Logger.info("Game saved successfully.")
        except Exception as e:
            Logger.error(f"Failed to save game: {e}")

    def load_game(self):
        new_manager = GameManager.load("saves/game0.json")
        if new_manager:
            self.game_manager = new_manager
            if self.backpack_scene:
                self.backpack_scene.game_manager = self.game_manager
            if self.nav_scene:
                self.nav_scene.game_manager = self.game_manager
            if self.minimap and self.game_manager.current_map:
                self.minimap.update_map(self.game_manager.current_map)
            Logger.info("Game Loaded Successfully!")
        else:
            Logger.error("Failed to load game save.")

    def check_teleport_proximity(self):
        if not self.game_manager.player or not self.game_manager.current_map:
            return

        player_pos = self.game_manager.player.position
        current_map = self.game_manager.current_map
        
        closest_teleport = None
        min_dist = float('inf')
        
        if hasattr(current_map, 'teleporters'):
            for teleport in current_map.teleporters:
                dx = player_pos.x - teleport.pos.x
                dy = player_pos.y - teleport.pos.y
                dist = (dx**2 + dy**2)**0.5
                
                if dist < (GameSettings.TILE_SIZE):
                    if dist < min_dist:
                        min_dist = dist
                        closest_teleport = teleport

        if closest_teleport:
            self.show_notification = True
            if input_manager.key_pressed(pg.K_SPACE):
                old_x = self.game_manager.player.position.x
                old_y = self.game_manager.player.position.y
                old_map = self.game_manager.current_map
                
                self.game_manager.player.position.x = closest_teleport.pos.x
                self.game_manager.player.position.y = closest_teleport.pos.y
                
                self.game_manager.try_switch_map()
                
                if self.minimap and self.game_manager.current_map:
                     self.minimap.update_map(self.game_manager.current_map)
                
                if self.game_manager.current_map == old_map:
                    self.game_manager.player.position.x = old_x
                    self.game_manager.player.position.y = old_y
                    if hasattr(self.game_manager.player, "direction"):
                        self.game_manager.player.direction = pg.Vector2(0, 0)
        else:
            self.show_notification = False

    @override
    def enter(self) -> None:
        sound_manager.play_bgm("RBY 103 Pallet Town.ogg")
        self.show_overlay = False
        if self.online_manager:
            self.online_manager.enter()

    @override
    def exit(self) -> None:
        if self.online_manager:
            self.online_manager.exit()

    @override
    def update(self, dt: float):
        if self.game_manager.player:
            self.game_manager.player.update(dt)
        for enemy in self.game_manager.current_enemy_trainers:
            enemy.update(dt)
            
        self.game_manager.bag.update(dt)

        for shop_keeper in self.game_manager.current_shop_keepers:
            shop_keeper.update(dt)
        for evolver in self.game_manager.current_evolvers:
            evolver.update(dt)
        for doctor in self.game_manager.current_doctors:
            doctor.update(dt)

        if self.game_manager.player and self.online_manager:
            # Send our position
            _ = self.online_manager.update(
                self.game_manager.player.position.x,
                self.game_manager.player.position.y,
                self.game_manager.current_map.path_name
            )
            
            # Update remote players
            current_players_data = self.online_manager.get_list_players()
            active_ids = set()

            for p_data in current_players_data:
                p_id = p_data.get('id', f"{p_data.get('x')}_{p_data.get('y')}")
                active_ids.add(p_id)

                # Initialize entity if new
                if p_id not in self.remote_players:
                    self.remote_players[p_id] = Entity(
                        p_data['x'], 
                        p_data['y'], 
                        self.game_manager, 
                        sprite_name="ow6"
                    )

                entity = self.remote_players[p_id]
                
                # Determine movement direction for animation
                target_x, target_y = p_data['x'], p_data['y']
                dx = target_x - entity.position.x
                dy = target_y - entity.position.y
                
                # Update position
                entity.position.x = target_x
                entity.position.y = target_y

                # Switch animation based on movement
                if abs(dx) > 0.1:
                    entity.animation.switch("right" if dx > 0 else "left")
                elif abs(dy) > 0.1:
                    entity.animation.switch("down" if dy > 0 else "up")
                else:
                    pass

                # animation
                entity.update(dt)
                
        self.bag_button.update(dt)
        self.backpack_scene.update(dt)
        self.nav_scene.update(dt)
        self.check_teleport_proximity()
        self.setting_button.update(dt)
        self.nav_button.update(dt)

        if self.show_overlay:
            mouse_pressed = pg.mouse.get_pressed()
            mouse_pos = pg.mouse.get_pos()
            self.checkbox_mute.update_mouse(mouse_pos, mouse_pressed, self.prev_mouse_pressed)
            self.slider_volume.update_mouse(mouse_pos, mouse_pressed, self.prev_mouse_pressed)

            if self.checkbox_mute.checked and not self.was_muted:
                self.saved_volume = self.slider_volume.get_value()
                self.slider_volume.value = 0
                self.slider_volume.handle_x = self.slider_volume.x
                sound_manager.set_volume(0.0)
                GameSettings.AUDIO_VOLUME = 0.0
                self.was_muted = True
            elif not self.checkbox_mute.checked and self.was_muted:
                self.slider_volume.value = self.saved_volume
                self.slider_volume.handle_x = int(self.slider_volume.x + self.slider_volume.width * self.saved_volume)
                sound_manager.set_volume(self.saved_volume)
                GameSettings.AUDIO_VOLUME = self.saved_volume
                self.was_muted = False

            if not self.checkbox_mute.checked:
                volume = self.slider_volume.get_value()
                sound_manager.set_volume(volume)
                GameSettings.AUDIO_VOLUME = volume

            self.prev_mouse_pressed = mouse_pressed
            self.button_back.update(dt)
            self.load_button.update(dt)
            self.save_button.update(dt)
            self.x_button.update(dt)

        if input_manager.key_pressed(pg.K_ESCAPE):
            self.show_overlay = False

    @override
    def draw(self, screen: pg.Surface):
        camera = self.game_manager.player.camera if self.game_manager.player else PositionCamera(0, 0)
        
        # 1. Draw World
        self.game_manager.current_map.draw(screen, camera)
        if self.game_manager.player:
            self.game_manager.player.draw(screen, camera)
        for enemy in self.game_manager.current_enemy_trainers:
            enemy.draw(screen, camera)
        self.game_manager.bag.draw(screen)
        for shop_keeper in self.game_manager.current_shop_keepers:
            shop_keeper.draw(screen, camera)
        for evolver in self.game_manager.current_evolvers:
            evolver.draw(screen,camera)
        for doctor in self.game_manager.current_doctors:
            doctor.draw(screen,camera)

        # 2. Draw Online (UPDATED)
        if self.online_manager and self.game_manager.player:
            for p_data in self.online_manager.get_list_players():
                # Only draw if they are on the same map
                if p_data["map"] == self.game_manager.current_map.path_name:
                    p_id = p_data.get('id', f"{p_data.get('x')}_{p_data.get('y')}")
                    
                    if p_id in self.remote_players:
                        # Draw the animated Entity
                        self.remote_players[p_id].draw(screen, camera)

        # 3. DRAW MINIMAP
        if self.minimap or self.show_overlay or self.backpack_scene.show_backpack or self.nav_scene.show_nav:
            if self.game_manager.player:
                self.minimap.draw(screen, self.game_manager.player.position)

        # 4. Draw UI
        self.setting_button.draw(screen)
        self.bag_button.draw(screen)
        
        # --- NOTIFICATION LOGIC ---
        if self.notify_icon:
            monsters = getattr(self.game_manager.bag, '_monsters_data', [])
            has_notification = False
            for pkmn in monsters:
                if pkmn.get('ready_to_evolve', False): 
                    has_notification = True
                    break
            
            if has_notification:
                screen.blit(self.notify_icon, (1115, 10))

        self.nav_button.draw(screen)
        self.earth_pic.update_pos(Position(1060,28))
        self.earth_pic.draw(screen)
        if self.show_notification:
            text_rect = self.notification_text.get_rect(center=(GameSettings.SCREEN_WIDTH // 2, GameSettings.SCREEN_HEIGHT - 100))
            screen.blit(self.notification_text, text_rect)
        
        if self.show_overlay:
            screen.blit(self.dark_surface, (0, 0))
            self.setting_backgroud.draw(screen)
            screen.blit(self.overlay_text_above, self.overlay_text_pos_above)
            screen.blit(self.overlay_text_below, self.overlay_text_pos_below)
            self.load_button.draw(screen)
            self.button_back.draw(screen)
            self.save_button.draw(screen)
            self.x_button.draw(screen)
            self.checkbox_mute.draw(screen)
            self.slider_volume.draw(screen)
            
        if self.backpack_scene.show_backpack:
            self.backpack_scene.draw(screen)
            
        if self.nav_scene.show_nav:
            self.nav_scene.draw(screen)
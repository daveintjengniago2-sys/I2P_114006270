import pygame as pg

from src.sprites import Sprite, BackgroundSprite
from src.utils import GameSettings, Position
from src.scenes.scene import Scene
from src.interface.components import Button
from src.core.services import scene_manager, sound_manager, input_manager
from typing import override

class Mutebox:
    def __init__(self, x, y, label, checked=False):
        self.rect = pg.Rect(x, y, 24, 24)
        self.checked = checked
        self.label = label
        self.font = pg.font.Font("assets/fonts/minecraft.ttf", 24)

    def update_mouse(self, mouse_pos, mouse_pressed, mouse_prev_pressed):
        # Detect click (left mouse -> pressed now but wasn't before)
        if mouse_pressed[0] and not mouse_prev_pressed[0]:
            if self.rect.collidepoint(mouse_pos):
                self.checked = not self.checked

    def draw(self, screen):
        pg.draw.rect(screen, (255, 255, 255), self.rect, 2)

        if self.checked:
            pg.draw.line(screen, (255,255,255), self.rect.topleft, self.rect.bottomright, 3)
            pg.draw.line(screen, (255,255,255), self.rect.bottomleft, self.rect.topright, 3)

        text_surf = self.font.render(self.label, True, (255,255,255))
        screen.blit(text_surf, (self.rect.right + 10, self.rect.y))

class Slider:
    def __init__(self, x, y, width, value=0.5):
        self.x = x
        self.y = y
        self.width = width
        self.value = value  # 0.0 - 1.0
        self.handle_radius = 8
        self.handle_x = int(self.x + self.width * self.value)
        self.dragging = False

        try:
            self.font = pg.font.Font("assets/fonts/minecraft.ttf", 20)
        except:
            self.font = pg.font.Font(None, 20)

    def update_mouse(self, mouse_pos, mouse_pressed, mouse_prev_pressed):
        mx, my = mouse_pos

        # If clicked on handle or bar → start dragging
        if mouse_pressed[0] and not mouse_prev_pressed[0]:
            if abs(mx - self.handle_x) < 15 and abs(my - self.y) < 15:
                self.dragging = True

        # If dragging, update handle
        if mouse_pressed[0] and self.dragging:
            self.handle_x = max(self.x, min(mx, self.x + self.width))
            self.value = (self.handle_x - self.x) / self.width

        # Stop dragging when mouse released
        if not mouse_pressed[0] and mouse_prev_pressed[0]:
            self.dragging = False

    def get_value(self):
        return self.value

    def draw(self, screen, label="Volume"):
        # Bar background
        pg.draw.line(screen, (180,180,180), (self.x, self.y), (self.x + self.width, self.y), 5)

        # Filled amount
        pg.draw.line(screen, (255,255,255), (self.x, self.y), (self.handle_x, self.y), 5)

        # Handle
        pg.draw.circle(screen, (255,255,255), (self.handle_x, self.y), self.handle_radius)

        # Text
        label_surf = self.font.render(f"{label}: {int(self.value*100)}%", True, (255,255,255))
        screen.blit(label_surf, (self.x + self.width + 12, self.y - 10))


class Setting_Scene(Scene):

    def __init__(self):
        super().__init__()

        self.background = BackgroundSprite("backgrounds/background1.png")

        self.settings_button = Button(
            "UI/button_back.png", "UI/button_back_hover.png",
            390, 490, 80, 80,
            lambda: scene_manager.change_scene("menu")
        )

        self.x_button_clicked = False
        self.x_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            x=865, y=170,
            width=40, height=40,
            on_click=self.button_x_close
        )

        # Setting menu box
        self.setting_backgroud = Sprite("UI/raw/UI_Flat_Frame03a.png", (570, 450))
        self.setting_backgroud.update_pos(Position(355, 150))

        # Title text
        try:
            self.setting_font = pg.font.Font("assets/fonts/minecraft.ttf", 36)
        except:
            self.setting_font = pg.font.Font(None, 36)

        self.setting_text = self.setting_font.render("SETTINGS", True, (255,255,255))
        self.setting_text_pos = (380, 180)

        self.checkbox_mute = Mutebox(400, 260, "Mute Audio", checked=False)

        self.slider_volume = Slider(400, 330, 240, value=0.5)

        # To detect clicks
        self.prev_mouse_pressed = pg.mouse.get_pressed()

        # Open immediately
        self.is_clicked = True
        
        # Save current volume
        self.saved_volume = self.slider_volume.get_value()
        self.was_muted = False

        self.last_volume = GameSettings.AUDIO_VOLUME if GameSettings.AUDIO_VOLUME > 0 else 0.5


    def button_x_close(self):
        self.x_button_clicked = True

    @override
    def enter(self):
            # Sync UI to current volume state
        self.slider_volume.value = GameSettings.AUDIO_VOLUME
        self.slider_volume.handle_x = int(
            self.slider_volume.x + self.slider_volume.width * GameSettings.AUDIO_VOLUME
        )
        self.checkbox_mute.checked = (GameSettings.AUDIO_VOLUME == 0)

    @override
    def update(self, dt):
        mouse_pressed = pg.mouse.get_pressed()
        mouse_pos = pg.mouse.get_pos()

        if input_manager.key_pressed(pg.K_SPACE) or self.x_button_clicked:
            self.x_button_clicked = False
            scene_manager.change_scene("menu")
            return

        # Update UI
        self.checkbox_mute.update_mouse(mouse_pos, mouse_pressed, self.prev_mouse_pressed)
        self.slider_volume.update_mouse(mouse_pos, mouse_pressed, self.prev_mouse_pressed)

        # --- Sync audio ---
        if self.checkbox_mute.checked:
            # Store last non-zero volume only once
            if GameSettings.AUDIO_VOLUME != 0:
                self.last_volume = self.slider_volume.get_value()
            sound_manager.set_volume(0.0)
            GameSettings.AUDIO_VOLUME = 0.0
            # Visually set slider to 0
            self.slider_volume.value = 0
            self.slider_volume.handle_x = self.slider_volume.x
        else:
            # If unmuting from 0, restore last_volume only once
            if self.slider_volume.value == 0:
                self.slider_volume.value = self.last_volume
                self.slider_volume.handle_x = int(self.slider_volume.x + self.slider_volume.width * self.last_volume)
            # Apply current slider value to volume
            volume = self.slider_volume.get_value()
            sound_manager.set_volume(volume)
            GameSettings.AUDIO_VOLUME = volume

        self.settings_button.update(dt)
        self.x_button.update(dt)
        self.prev_mouse_pressed = mouse_pressed

    @override
    def draw(self, screen: pg.Surface):
        self.background.draw(screen)

        if self.is_clicked:
            self.setting_backgroud.draw(screen)
            self.settings_button.draw(screen)
            screen.blit(self.setting_text, self.setting_text_pos)
            self.x_button.draw(screen)
            self.checkbox_mute.draw(screen)
            self.slider_volume.draw(screen)

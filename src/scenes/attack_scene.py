import pygame as pg

# --- EXISTING AttackAnimation CLASS (Keep this as is) ---
class AttackAnimation:
    def __init__(self, image_path, x, y, scale=2.0, speed=0.1):
        self.frames = []
        self.frame_index = 0
        self.animation_timer = 0
        self.animation_speed = speed
        self.finished = False
        self.x = x
        self.y = y
        
        try:
            sheet = pg.image.load(image_path).convert_alpha()
            # Assumption: 5 frames per FX sheet
            num_frames = 5
            frame_width = sheet.get_width() // num_frames
            frame_height = sheet.get_height()

            for i in range(num_frames):
                frame = sheet.subsurface((i * frame_width, 0, frame_width, frame_height))
                scaled_size = (int(frame_width * scale), int(frame_height * scale))
                self.frames.append(pg.transform.scale(frame, scaled_size))
                
        except Exception as e:
            print(f"Failed to load FX {image_path}: {e}")
            self.finished = True

    def update(self, dt):
        if self.finished or not self.frames: return
        self.animation_timer += dt
        if self.animation_timer >= self.animation_speed:
            self.animation_timer = 0
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.finished = True

    def draw(self, screen):
        if not self.finished and self.frames:
            if self.frame_index < len(self.frames):
                frame = self.frames[self.frame_index]
                # Center the effect
                rect = frame.get_rect(center=(self.x, self.y))
                screen.blit(frame, rect)


# --- NEW CLASS: PokemonSprite ---
class PokemonSprite:
    def __init__(self, idle_path, attack_path, x, y, scale=3.5, is_flipped=False):
        self.x = x
        self.y = y
        self.scale = scale
        self.is_flipped = is_flipped
        
        # Load Animation Strips
        self.idle_frames = self.load_spritesheet(idle_path)
        self.attack_frames = self.load_spritesheet(attack_path)
        
        # State Management
        self.state = 'idle'  # 'idle' or 'attacking'
        self.frames = self.idle_frames
        self.frame_index = 0
        self.timer = 0
        self.anim_speed = 0.15
        
        # Default image if loading fails
        self.image = self.frames[0] if self.frames else pg.Surface((50,50))

    def load_spritesheet(self, path):
        frames = []
        try:
            sheet = pg.image.load(path).convert_alpha()
            
            # Auto-detect frames (Assume square-ish frames or default to 4)
            sheet_w = sheet.get_width()
            sheet_h = sheet.get_height()
            
            # If width is much larger than height, it's likely a strip.
            # Estimate frame count based on height (assuming square frames)
            if sheet_w > sheet_h:
                num_frames = max(1, round(sheet_w / sheet_h))
            else:
                num_frames = 1 # Single image fallback
            
            frame_width = sheet_w // num_frames
            
            for i in range(num_frames):
                # Cut frame
                rect = (i * frame_width, 0, frame_width, sheet_h)
                frame = sheet.subsurface(rect)
                
                # Scale
                new_size = (int(frame_width * self.scale), int(sheet_h * self.scale))
                frame = pg.transform.scale(frame, new_size)
                
                # Flip (for enemy)
                if self.is_flipped:
                    frame = pg.transform.flip(frame, True, False)
                    
                frames.append(frame)
                
        except Exception as e:
            print(f"Error loading sprite {path}: {e}")
            # Red square fallback
            fallback = pg.Surface((50, 50))
            fallback.fill((255, 0, 0))
            frames.append(fallback)
            
        return frames

    def play_attack(self):
        """Switch to attack animation."""
        if self.state != 'attacking':
            self.state = 'attacking'
            self.frames = self.attack_frames
            self.frame_index = 0
            self.timer = 0
            self.anim_speed = 0.1 # Faster attack

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.anim_speed:
            self.timer = 0
            self.frame_index += 1
            
            # Animation End Logic
            if self.frame_index >= len(self.frames):
                if self.state == 'attacking':
                    # Return to Idle
                    self.state = 'idle'
                    self.frames = self.idle_frames
                    self.frame_index = 0
                    self.anim_speed = 0.15
                else:
                    # Loop Idle
                    self.frame_index = 0
            
            # Update current image
            if self.frames:
                self.image = self.frames[self.frame_index]

    def draw(self, screen):
        if self.image:
            # Draw bottom-centered
            rect = self.image.get_rect(midbottom=(self.x, self.y))
            screen.blit(self.image, rect)
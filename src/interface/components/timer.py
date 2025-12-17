import pygame

class ShopTimer:
    def __init__(self, x: int, y: int, font_path: str = "assets/fonts/minecraft.ttf", font_size: int = 24):
        self.position = (x, y)
        self.font = pygame.font.Font(font_path, font_size)
        
        # Colors
        self.color_normal = (255, 255, 255) # White
        self.color_urgent = (255, 50, 50)   # Red (for last 10 seconds)

    def draw(self, screen: pygame.Surface, time_remaining: float):
        # 1. Format the time (MM:SS)
        total_seconds = int(time_remaining)
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        time_text = f"{minutes:02}:{seconds:02}"
        
        # 2. Determine Color (Turn red if less than 10 seconds)
        color = self.color_urgent if total_seconds <= 10 else self.color_normal

        # 3. Render and Blit
        # We render "Restock: 05:00"
        surface = self.font.render(f"Restock: {time_text}", True, color)
        screen.blit(surface, self.position)
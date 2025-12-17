from dataclasses import dataclass
from typing import List, Optional, Dict

@dataclass
class Move:
    id: str
    name: str
    power: int
    type: str
    anim_img: str

@dataclass
class Pokemon:
    id: str
    name: str
    sprite_idle: str
    sprite_attack: str
    sprite_path : str
    element_type: str
    moves: List[str]
    min_level: int = 1
    max_level: int = 100
    evolution_next: Optional[str] = None

class GameRegistry:
    def __init__(self):
        self.moves: Dict[str, Move] = {}
        self.pokedex: Dict[str, Pokemon] = {}
        self._load_data()

    def get_move(self, move_id: str) -> Optional[Move]:
        return self.moves.get(move_id)

    def get_pokemon(self, pokemon_id: str) -> Optional[Pokemon]:
        return self.pokedex.get(pokemon_id)

    def _load_data(self):
        raw_data = {
            "moves": {
                "tackle": { "name": "Tackle", "power": 40, "type": "neutral", "anim_img": "attack7.png" },
                "growl": { "name": "Growl", "power": 0, "type": "neutral", "anim_img": "attack7.png" },
                "vine_whip": { "name": "Vine Whip", "power": 45, "type": "grass", "anim_img": "attack6.png" },
                "razor_leaf": { "name": "Razor Leaf", "power": 55, "type": "grass", "anim_img": "attack6.png" },
                "seed_bomb": { "name": "Seed Bomb", "power": 80, "type": "grass", "anim_img": "attack6.png" },
                "thunderbolt": { "name": "Thunderbolt", "power": 90, "type": "neutral", "anim_img": "attack2.png" },
                "quick_attack": { "name": "Quick Attack", "power": 40, "type": "neutral", "anim_img": "attack7.png" },
                "iron_tail": { "name": "Iron Tail", "power": 100, "type": "neutral", "anim_img": "attack2.png" },
                "thunder_wave": { "name": "Thunder Wave", "power": 0, "type": "neutral", "anim_img": "attack7.png" },
                "water_gun": { "name": "Water Gun", "power": 40, "type": "water", "anim_img": "attack3.png" },
                "bubble": { "name": "Bubble", "power": 40, "type": "water", "anim_img": "attack3.png" },
                "hydro_pump": { "name": "Hydro Pump", "power": 110, "type": "water", "anim_img": "attack1.png" },
                "surf": { "name": "Surf", "power": 90, "type": "water", "anim_img": "attack3.png" },
                "flamethrower": { "name": "Flamethrower", "power": 90, "type": "fire", "anim_img": "attack4.png" },
                "ember": { "name": "Ember", "power": 40, "type": "fire", "anim_img": "attack4.png" },
                "scratch": { "name": "Scratch", "power": 40, "type": "neutral", "anim_img": "attack7.png" },
                "bite": { "name": "Bite", "power": 60, "type": "neutral", "anim_img": "attack7.png" },
                "hyper_beam": { "name": "Hyper Beam", "power": 150, "type": "neutral", "anim_img": "attack5.png" },
                "solar_beam": { "name": "Solar Beam", "power": 120, "type": "grass", "anim_img": "attack6.png" },
                "sleep_powder": { "name": "Sleep Powder", "power": 0, "type": "neutral", "anim_img": "attack7.png" },
                "struggle": { "name": "Struggle", "power": 50, "type": "neutral", "anim_img": "attack7.png" },
                "rest": { "name": "Rest", "power": 0, "type": "neutral", "anim_img": "rest.png" },
                "headbutt": { "name": "Headbutt", "power": 70, "type": "neutral", "anim_img": "attack7.png" },
                "fly": { "name": "Fly", "power": 90, "type": "flying", "anim_img": "fly.png" }
            },
            "pokemon": {
                # --- ALL POKEMON NOW HAVE 'sprite_idle' AND 'sprite_attack' ---
                
                "greenchu": { 
                    "name": "Greenchu", 
                    "sprite_idle": "sprites/sprite1_idle.png",
                    "sprite_attack": "sprites/sprite1_attack.png",
                    "sprite_path": "menu_sprites/menusprite1.png",
                    "element_type": "grass", 
                    "evolution_next": "chuchu", 
                    "moves": ["tackle", "growl", "vine_whip","quick_attack"],
                    "min_level" : 1, 
                    "max_level" : 29
                },
                
                "chuchu": { 
                    "name": "Chuchu", 
                    "sprite_idle": "sprites/sprite2_idle.png",
                    "sprite_attack": "sprites/sprite2_attack.png",
                    "sprite_path": "menu_sprites/menusprite2.png",
                    "element_type": "grass", 
                    "evolution_next": "veganchu", 
                    "moves": ["vine_whip", "razor_leaf", "quick_attack", "tackle"],
                    "min_level" : 30,
                    "max_level": 50
                },
                
                "veganchu": { 
                    "name": "Veganchu", 
                    "sprite_idle": "sprites/sprite3_idle.png", 
                    "sprite_attack": "sprites/sprite3_attack.png", 
                    "sprite_path": "menu_sprites/menusprite3.png",
                    "element_type": "grass", 
                    "evolution_next": None, 
                    "moves": ["thunderbolt", "iron_tail", "seed_bomb", "thunder_wave"],
                    "min_level" : 50, 
                    "max_level":100
                },
                
                "ratasf": { 
                    "name": "Ratasf", 
                    "sprite_idle": "sprites/sprite7_idle.png", 
                    "sprite_attack": "sprites/sprite7_attack.png", 
                    "sprite_path": "menu_sprites/menusprite7.png",
                    "element_type": "fire", 
                    "evolution_next": "rockrat", 
                    "moves": ["scratch", "tackle", "quick_attack","headbutt"],
                    "min_level" : 1, 
                    "max_level" : 29
                },
                
                "rockrat": { 
                    "name": "Rockrat", 
                    "sprite_idle": "sprites/sprite8_idle.png", 
                    "sprite_attack": "sprites/sprite8_attack.png", 
                    "sprite_path": "menu_sprites/menusprite8.png",
                    "element_type": "fire", 
                    "evolution_next": "hotasf", 
                    "moves": ["bite", "razor_leaf", "quick_attack","flamethrower"],
                    "min_level" : 30, 
                    "max_level" : 50 
                },
                
                "hotasf": { 
                    "name": "Hotasf", 
                    "sprite_idle": "sprites/sprite9_idle.png", 
                    "sprite_attack": "sprites/sprite9_attack.png", 
                    "sprite_path": "menu_sprites/menusprite9.png",
                    "element_type": "fire", 
                    "evolution_next": None, 
                    "moves": ["solar_beam", "flamethrower", "iron_tail", "hyper_beam"],
                    "min_level" : 50, 
                    "max_level" : 100
                },
                
                "capybara": { 
                    "name": "Capybara", 
                    "sprite_idle": "sprites/sprite4_idle.png", 
                    "sprite_attack": "sprites/sprite4_attack.png", 
                    "sprite_path": "menu_sprites/menusprite4.png",
                    "element_type": "normal", 
                    "evolution_next": None, 
                    "moves": ["tackle", "rest", "headbutt", "water_gun"],
                    "min_level" : 5, 
                    "max_level":50 
                },
                
                "cuit-cuit": { 
                    "name": "Cuit-Cuit", 
                    "sprite_idle": "sprites/sprite5_idle.png", 
                    "sprite_attack": "sprites/sprite5_attack.png", 
                    "sprite_path": "menu_sprites/menusprite5.png",
                    "element_type": "normal", 
                    "evolution_next": None, 
                    "moves": ["bite", "scratch", "fly", "quick_attack"],
                    "min_level" : 5,
                    "max_level": 50 
                },
                
                "damncold": { 
                    "name": "Damncold", 
                    "sprite_idle": "sprites/sprite6_idle.png", 
                    "sprite_attack": "sprites/sprite6_attack.png", 
                    "sprite_path": "menu_sprites/menusprite6.png",
                    "element_type": "water", 
                    "evolution_next": None, 
                    "moves": ["hydro_pump", "surf", "bite", "bubble"],
                    "min_level" : 10, 
                    "max_level" : 50
                },
                
                "micake": { 
                    "name": "Micake", 
                    "sprite_idle": "sprites/sprite10_idle.png", 
                    "sprite_attack": "sprites/sprite10_attack.png", 
                    "sprite_path": "menu_sprites/menusprite10.png",
                    "element_type": "normal", 
                    "evolution_next": "snakey", 
                    "moves": ["quick_attack", "headbutt", "bite", "rest"],
                    "min_level" : 1, 
                    "max_level" : 29
                },
                
                "snakey": { 
                    "name": "Snakey", 
                    "sprite_idle": "sprites/sprite11_idle.png", 
                    "sprite_attack": "sprites/sprite11_attack.png", 
                    "sprite_path": "menu_sprites/menusprite11.png",
                    "element_type": "normal", 
                    "evolution_next": None, 
                    "moves": ["bite", "growl", "iron_tail", "tackle"],
                    "min_level" : 30, 
                    "max_level" : 50
                },
                
                "dolp": { 
                    "name": "Dolp", 
                    "sprite_idle": "sprites/sprite12_idle.png", 
                    "sprite_attack": "sprites/sprite12_attack.png", 
                    "sprite_path": "menu_sprites/menusprite12.png",
                    "element_type": "water", 
                    "evolution_next": "dolpine", 
                    "moves": ["headbutt", "bubble", "quick_attack", "bubble"],
                    "min_level" : 1, 
                    "max_level": 29
                },
                
                "dolpine": { 
                    "name": "Dolpine", 
                    "sprite_idle": "sprites/sprite13_idle.png", 
                    "sprite_attack": "sprites/sprite13_attack.png", 
                    "sprite_path": "menu_sprites/menusprite13.png",
                    "element_type": "water", 
                    "evolution_next": "dolfine", 
                    "moves": ["bubble", "surf", "water_gun", "headbutt"],
                    "min_level" : 30, 
                    "max_level" : 50
                },
                
                "dolfine": { 
                    "name": "Dolfine", 
                    "sprite_idle": "sprites/sprite14_idle.png", 
                    "sprite_attack": "sprites/sprite14_attack.png", 
                    "sprite_path": "menu_sprites/menusprite14.png",
                    "element_type": "water", 
                    "evolution_next": None, 
                    "moves": ["hydro_pump", "bubble", "water_gun", "iron_tail"],
                    "min_level" : 50, 
                    "max_level": 100 
                },
                
                "beans": { 
                    "name": "Beans", 
                    "sprite_idle": "sprites/sprite15_idle.png", 
                    "sprite_attack": "sprites/sprite15_attack.png", 
                    "sprite_path": "menu_sprites/menusprite15.png",
                    "element_type": "grass", 
                    "evolution_next": "caterbeans", 
                    "moves": ["quick_attack", "headbutt", "seed_bomb", "tackle"],
                    "min_level" : 1, 
                    "max_level" : 29
                },
                
                "caterbeans": { 
                    "name": "Caterbeans", 
                    "sprite_idle": "sprites/sprite16_idle.png", 
                    "sprite_attack": "sprites/sprite16_attack.png", 
                    "sprite_path": "menu_sprites/menusprite16.png",
                    "element_type": "grass", 
                    "evolution_next": None, 
                    "moves": ["hyper_beam", "razor_leaf", "vine_whip", "solar_beam"],
                    "min_level" : 30, 
                    "max_level": 50
                }
            }
        }

        # Parsing Moves
        for move_id, move_data in raw_data["moves"].items():
            self.moves[move_id] = Move(
                id=move_id,
                name=move_data["name"],
                power=move_data["power"],
                type=move_data["type"],
                anim_img=move_data["anim_img"]
            )

        # Parsing Pokemon (Simplified now that data is uniform)
        for poke_id, poke_data in raw_data["pokemon"].items():
            self.pokedex[poke_id] = Pokemon(
                id=poke_id,
                name=poke_data["name"],
                sprite_idle=poke_data["sprite_idle"],
                sprite_attack=poke_data["sprite_attack"],
                sprite_path=poke_data["sprite_path"],
                element_type=poke_data["element_type"],
                evolution_next=poke_data["evolution_next"],
                moves=poke_data["moves"],
                min_level=poke_data.get("min_level", 1),
                max_level=poke_data.get("max_level", 100)
            )

# --- usage example ---
if __name__ == "__main__":
    game = GameRegistry()
    # Test Greenchu
    p1 = game.get_pokemon("greenchu")
    if p1:
        print(f"Name: {p1.name}")
        print(f"Idle: {p1.sprite_idle}")
        print(f"Attack: {p1.sprite_attack}")
        print("-" * 20)
        
    # Test Chuchu (to ensure it still works with the new structure)
    p2 = game.get_pokemon("chuchu")
    if p2:
        print(f"Name: {p2.name}")
        print(f"Idle: {p2.sprite_idle}")
        print(f"Attack: {p2.sprite_attack}")
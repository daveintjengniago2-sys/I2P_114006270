import pygame as pg
import random
import math
from typing import override

from src.utils import GameSettings, Position
from src.sprites import BackgroundSprite, Sprite
from src.scenes.scene import Scene
from src.interface.components import Button
from src.core.services import scene_manager, sound_manager, input_manager

# --- IMPORT ANIMATION CLASS ---
from src.scenes.attack_scene import AttackAnimation, PokemonSprite

# --- IMPORT DATA REGISTRY ---
# Assuming pokemon.py is in src/data/ or similar. Adjust import path as needed.
from src.data.pokemon import GameRegistry

# --- TYPE EFFECTIVENESS CHART ---
TYPE_CHART = {
    "fire":   {"grass": 2.0, "water": 0.5, "fire": 0.5, "neutral": 1.0},
    "water":  {"fire": 2.0, "grass": 0.5, "water": 0.5, "neutral": 1.0},
    "grass":  {"water": 2.0, "fire": 0.5, "grass": 0.5, "neutral": 1.0},
    "neutral": {"fire": 1.0, "water": 1.0, "grass": 1.0, "neutral": 1.0},
    "flying": {"grass": 2.0, "neutral": 1.0} # Added flying for basic compatibility
}

class Battle_Scene(Scene):
    def __init__(self):
        super().__init__()
        
        # Initialize the Data Registry
        self.registry = GameRegistry()

        self.player_pokemon = None
        self.enemy_pokemon = None
        self.game_manager = None 
        
        # Battle State
        self.player_damage_multiplier = 1.0
        self.player_defense_multiplier = 1.0
        self.stun_duration = 0
        
        # Spell Counters
        self.strength_used_count = 0
        self.defense_used_count = 0
        self.stun_used_count = 0
        
        # --- ANIMATION SYSTEM ---
        self.active_animation = None
        self.animation_queue = [] 
        
        # Target positions
        self.enemy_pos = (850, 500)  
        self.player_pos = (275, 500) 

        # --- UI Assets ---
        self.font = pg.font.Font("assets/fonts/minecraft.ttf", 26)
        self.hp_font = pg.font.Font("assets/fonts/minecraft.ttf", 14)
        self.btn_font = pg.font.Font("assets/fonts/minecraft.ttf", 14) 
        
        self.background = BackgroundSprite("backgrounds/background1.png")
        self.ui_panel = pg.image.load("assets/images/UI/raw/UI_Flat_Frame03a.png").convert_alpha()
        self.ui_panel = pg.transform.scale(self.ui_panel, (GameSettings.SCREEN_WIDTH - 40, 200))

        self.player_sprite = pg.Surface((0,0))
        self.enemy_sprite = pg.Surface((0,0))

        self.text_list = []
        self.text_index = 0
        
        # --- SWITCH MENU ASSETS ---
        self.show_switch_menu = False
        self.current_switch_page = 0
        self.switch_items_per_page = 12 
        
        self.dark_surface = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        self.dark_surface.fill((0, 0, 0, 150))
        
        self.backpack_bg = Sprite("UI/raw/UI_Flat_Frame03a.png", (700, 500)) 
        self.backpack_bg.update_pos(Position(290, 145))
        
        self.switch_close_btn = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            x=940, y=160, width=40, height=40,
            on_click=self.close_switch_menu
        )
        
        nav_y = 590
        self.switch_prev_btn = Button(
            "UI/raw/UI_Flat_Button01a_2.png", "UI/raw/UI_Flat_Button02a_2.png",
            x=350, y=nav_y, width=100, height=40,
            on_click=self.prev_switch_page
        )
        self.switch_next_btn = Button(
            "UI/raw/UI_Flat_Button01a_2.png", "UI/raw/UI_Flat_Button02a_2.png",
            x=830, y=nav_y, width=100, height=40,
            on_click=self.next_switch_page
        )
        
        # --- BATTLE MENU BUTTONS ---
        btn_y = GameSettings.SCREEN_HEIGHT - 180
        sub_y_1 = btn_y - 10
        sub_y_2 = btn_y + 50
        
        self.attack_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=500, y=sub_y_1, width=180, height=50, 
            on_click=self.attack_menu_click
        )
        self.item_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=700, y=sub_y_1, width=180, height=50, 
            on_click=self.item_menu_click
        )
        self.switch_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=500, y=sub_y_2, width=180, height=50, 
            on_click=self.switch_menu_click
        )
        self.run_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=700, y=sub_y_2, width=180, height=50, 
            on_click=self.run_click
        )

        self.back_button = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=900, y=sub_y_1 + 30, width=180, height=50, on_click=self.back_click
        )

        self.move_btn_1 = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=500, y=sub_y_1, width=180, height=50, on_click=lambda: self.use_move(0)
        )
        self.move_btn_2 = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=700, y=sub_y_1, width=180, height=50, on_click=lambda: self.use_move(1)
        )
        self.move_btn_3 = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=500, y=sub_y_2, width=180, height=50, on_click=lambda: self.use_move(2)
        )
        self.move_btn_4 = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=700, y=sub_y_2, width=180, height=50, on_click=lambda: self.use_move(3)
        )

        self.item_btn_potion = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=500, y=sub_y_1, width=180, height=50, on_click=lambda: self.use_item("Potion")
        )
        self.item_btn_strength = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=700, y=sub_y_1, width=180, height=50, on_click=lambda: self.use_item("Strength")
        )
        self.item_btn_defense = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=500, y=sub_y_2, width=180, height=50, on_click=lambda: self.use_item("Defense")
        )
        self.item_btn_stun = Button(
            "UI/raw/UI_Flat_Button01a_3.png", "UI/raw/UI_Flat_Button01a_1.png", 
            x=700, y=sub_y_2, width=180, height=50, on_click=lambda: self.use_item("Stun")
        )

    def assign_data_from_registry(self, pokemon_dict):
        if not pokemon_dict: return

        # Normalize name to match registry keys
        poke_key = pokemon_dict.get("name", "").lower().replace(" ", "_")
        
        # 1. Fetch Pokemon Data from Registry
        registry_mon = self.registry.get_pokemon(poke_key)
        
        if not registry_mon:
            print(f"Warning: Pokemon '{poke_key}' not found in registry. No moves assigned.")
            pokemon_dict["moves"] = []
            pokemon_dict["element_type"] = "neutral"
            return

        # 2. Update Type and Sprite if missing/outdated
        pokemon_dict["element_type"] = registry_mon.element_type
        
        # --- ADD THESE TWO LINES ---
        # This ensures the player pokemon uses the animated sprites defined in the registry
        pokemon_dict["sprite_idle"] = registry_mon.sprite_idle
        pokemon_dict["sprite_attack"] = registry_mon.sprite_attack
        # ---------------------------

        # 3. Resolve Moves
        resolved_moves = []
        for move_id in registry_mon.moves:
            move_obj = self.registry.get_move(move_id)
            if move_obj:
                resolved_moves.append({
                    "name": move_obj.name,
                    "power": move_obj.power,
                    "type": move_obj.type,
                    "anim_img": move_obj.anim_img
                })
        
        pokemon_dict["moves"] = resolved_moves

    
    def ensure_debug_items(self):
        if not self.game_manager: return
        items = getattr(self.game_manager.bag, '_items_data', [])
        
        needed_items = [
            {"name": "Strengthening spell", "count": 5},
            {"name": "Defense spell", "count": 5},
            {"name": "Stun spell", "count": 5}
        ]
        
        for needed in needed_items:
            found = False
            for bag_item in items:
                if bag_item["name"] == needed["name"]:
                    found = True
                    break
            
            if not found:
                items.append(needed.copy())

    def calculate_damage(self, attacker, defender, move_data, is_player_attacking):
        power = move_data.get("power", 0)
        if power == 0: return 0, 1.0 
        
        atk_type = move_data.get("type", attacker.get("element_type", "neutral")).lower()
        def_type = defender.get("element_type", "neutral").lower()

        multiplier = 1.0
        if atk_type in TYPE_CHART:
            multiplier = TYPE_CHART[atk_type].get(def_type, 1.0)

        atk_lvl = attacker.get('level', 1)
        def_lvl = defender.get('level', 1)
        
        level_factor = (2 * atk_lvl / 5) + 2
        stat_ratio = atk_lvl / def_lvl 
        
        raw_damage = ((level_factor * power * stat_ratio) / 50) + 2
        
        raw_damage *= multiplier 
        
        if is_player_attacking:
            raw_damage *= self.player_damage_multiplier
        else:
            raw_damage *= (1.0 / self.player_defense_multiplier) 

        variance = random.uniform(0.85, 1.0)
        final_damage = int(raw_damage * variance)
        
        return max(1, final_damage), multiplier

    def setup_battle(self, player_pokemon, enemy_pokemon, game_manager):
            sound_manager.play_bgm("RBY 107 Battle! (Trainer).ogg")
            self.game_manager = game_manager
            
            # Reset battle variables
            self.player_damage_multiplier = 1.0
            self.player_defense_multiplier = 1.0
            self.stun_duration = 0
            self.strength_used_count = 0
            self.defense_used_count = 0
            self.stun_used_count = 0
            enemy_list = list(self.registry.pokedex.keys())
            
            if enemy_list:
                # Pick one random key
                chosen_key = random.choice(enemy_list)
                
                # Fetch data from Registry
                data = self.registry.get_pokemon(chosen_key)
                
                # --- LEVEL GENERATION LOGIC ---
                min_lvl = getattr(data, 'min_level', 1)
                max_lvl = getattr(data, 'max_level', 30)
                
                # Ensure min isn't accidentally higher than max
                if min_lvl > max_lvl:
                    min_lvl = max_lvl
                
                # Random level in range
                rand_level = random.randint(min_lvl, max_lvl)
                
                # Calculate HP based on level
                calculated_hp = rand_level * 10
                
                self.enemy_pokemon = {
                    "name": data.name,
                    "level": rand_level,
                    "hp": calculated_hp,
                    "max_hp": calculated_hp,
                    "sprite_idle": getattr(data, 'sprite_idle', 'menu_sprites/menusprite4.png'),
                    "sprite_attack": getattr(data, 'sprite_attack', 'menu_sprites/menusprite4.png'),
                    "element_type": getattr(data, 'element_type', 'neutral'),
                    "moves": [] 
                }
                
                # Load moves
                for move_id in data.moves:
                    move_obj = self.registry.get_move(move_id)
                    if move_obj:
                        self.enemy_pokemon["moves"].append({
                            "name": move_obj.name,
                            "power": move_obj.power,
                            "type": move_obj.type,
                            "anim_img": move_obj.anim_img
                        })
            else:
                print("Error: No Pokemon found in registry!")
                self.enemy_pokemon = None

            monsters = getattr(self.game_manager.bag, '_monsters_data', [])
            
            if not monsters:
                self.player_pokemon = None
                self.enemy_pokemon = None
                self.text_list = ["You don't have any Pokemon!", "Escaped safely."]
                self.text_index = 0
                return

            self.player_pokemon = None
            for monster in monsters:
                if monster['hp'] > 0:
                    self.player_pokemon = monster
                    break
            
            if self.player_pokemon is None:
                self.player_pokemon = None
                self.enemy_pokemon = None 
                self.text_list = ["You have no usable Pokemon!", "Escaped safely."]
                self.text_index = 0
                return
            
            self.ensure_debug_items()
            
            # Load player moves from registry
            self.assign_data_from_registry(self.player_pokemon)

            # Set up intro text
            if self.enemy_pokemon:
                name = self.enemy_pokemon['name']
                lvl = self.enemy_pokemon['level']
                self.text_list = [f"Wild {name} appeared!", f"It is Level {lvl}.", "What will you do?"]
            else:
                self.text_list = ["Enemy appeared!", "What will you do?"]
                
            self.text_index = 0
            self.load_sprites()

    # In battle_scene.py

    def load_sprites(self):
        try:
            # PLAYER SPRITE
            if self.player_pokemon:
                p_idle = self.player_pokemon.get('sprite_idle', 'menu_sprites/menusprite1.png')
                p_attack = self.player_pokemon.get('sprite_attack', p_idle)
                
                if not p_idle.startswith("assets/images/"): p_idle = f"assets/images/{p_idle}"
                if not p_attack.startswith("assets/images/"): p_attack = f"assets/images/{p_attack}"
                
                self.player_sprite = PokemonSprite(
                    idle_path=p_idle, 
                    attack_path=p_attack, 
                    x=self.player_pos[0],
                    y=self.player_pos[1],
                    scale=3.5, 
                    is_flipped=True
                )
            
            # --- ENEMY SPRITE ---
            if self.enemy_pokemon:
                e_idle = self.enemy_pokemon.get('sprite_idle', 'menu_sprites/menusprite4.png')
                e_attack = self.enemy_pokemon.get('sprite_attack', e_idle)

                if not e_idle.startswith("assets/images/"): e_idle = f"assets/images/{e_idle}"
                if not e_attack.startswith("assets/images/"): e_attack = f"assets/images/{e_attack}"
                
                self.enemy_sprite = PokemonSprite(
                    idle_path=e_idle, 
                    attack_path=e_attack, 
                    x=self.enemy_pos[0], 
                    y=self.enemy_pos[1], 
                    scale=3.5, 
                    is_flipped=False
                )
                
        except Exception as e:
            print(f"Sprite loading error: {e}")
        

    def get_item_count(self, item_name_key):
        if not self.game_manager: return 0
        items = getattr(self.game_manager.bag, '_items_data', [])
        
        name_map = {
            "Potion": "Potion",
            "Strength": "Strengthening spell", 
            "Defense": "Defense spell",
            "Stun": "Stun spell"
        }
        target_name = name_map.get(item_name_key, item_name_key)
        
        for item in items:
            if item["name"] == target_name: 
                return item["count"]
        return 0
    
    def consume_item(self, item_name_key):
        if not self.game_manager: return False
        items = getattr(self.game_manager.bag, '_items_data', [])
        
        name_map = {
            "Potion": "Potion",
            "Strength": "Strengthening spell",
            "Defense": "Defense spell",
            "Stun": "Stun spell"
        }
        target_name = name_map.get(item_name_key, item_name_key)

        for item in items:
            if item["name"] == target_name:
                if item["count"] > 0:
                    item["count"] -= 1
                    return True
        return False

    def trigger_attack_animation(self, move_data, is_player_attacking):
        base_pos = self.enemy_pos if is_player_attacking else self.player_pos
        
        impact_x = base_pos[0]
        impact_y = base_pos[1] - 120

        image_name = move_data.get("anim_img", "attack2.png")
        full_path = f"assets/images/attack/{image_name}" 

        new_anim = AttackAnimation(full_path, impact_x, impact_y)
        self.animation_queue.append(new_anim)

        if is_player_attacking:
            if self.player_sprite:
                self.player_sprite.play_attack() 
        else:
            if self.enemy_sprite:
                self.enemy_sprite.play_attack()

    def attack_menu_click(self):
        self.text_list = ["Select a move..."]
        self.text_index = 0

    def item_menu_click(self):
        self.text_list = ["Select an item..."]
        self.text_index = 0
        
    def switch_menu_click(self):
        self.show_switch_menu = True
        self.current_switch_page = 0 
        self.text_list = ["Select a Pokemon to switch..."]
        self.text_index = 0

    def close_switch_menu(self):
        if self.player_pokemon and self.player_pokemon['hp'] <= 0:
            self.text_list = ["You must choose a Pokemon!"]
            self.text_index = 0
            return

        self.show_switch_menu = False
        self.text_list = ["What will you do?"]
        self.text_index = 0
        
    def prev_switch_page(self):
        if self.current_switch_page > 0:
            self.current_switch_page -= 1

    def next_switch_page(self):
        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        total_pages = math.ceil(len(monsters) / self.switch_items_per_page)
        if self.current_switch_page < total_pages - 1:
            self.current_switch_page += 1

    def attempt_switch(self, new_pokemon):
        if new_pokemon['hp'] <= 0:
            self.text_list = [f"{new_pokemon['name']} is fainted!", "Please choose another Pokemon."]
            self.text_index = 0
            return

        if self.player_pokemon and new_pokemon is self.player_pokemon:
            self.text_list = [f"{new_pokemon['name']} is already in battle!", "Select a different Pokemon."]
            self.text_index = 0
            return


        self.show_switch_menu = False
        old_name = self.player_pokemon['name'] if self.player_pokemon else "Pokemon"
        self.player_pokemon = new_pokemon
        

        self.player_damage_multiplier = 1.0
        self.player_defense_multiplier = 1.0
        self.strength_used_count = 0
        self.defense_used_count = 0
        self.stun_used_count = 0
        

        self.assign_data_from_registry(self.player_pokemon)
        self.load_sprites()
        
        self.text_list = [
            f"Come back, {old_name}!",
            f"Go! {new_pokemon['name']}!",
            "What will you do?" 
        ]
        self.text_index = 0

    def back_click(self):
        self.text_list = ["What will you do?"]
        self.text_index = 0
        
    def use_move(self, move_index):
        if not self.player_pokemon or not self.enemy_pokemon: return
        moves = self.player_pokemon.get("moves", [])
        
        if move_index < len(moves):
            move = moves[move_index]
        else:
            move = {"name": "Struggle", "power": 10, "type": "neutral"}

        move_name = move["name"]
        base_power = move.get("power", 0)

        dmg, effectiveness = self.calculate_damage(self.player_pokemon, self.enemy_pokemon, move, is_player_attacking=True)

        self.enemy_pokemon['hp'] -= dmg
        if self.enemy_pokemon['hp'] < 0: self.enemy_pokemon['hp'] = 0
        
        self.trigger_attack_animation(move, is_player_attacking=True)
        
        self.text_list = [f"{self.player_pokemon['name']} used {move_name}!"]
        
        if base_power > 0:
            self.text_list.append(f"It dealt {dmg} damage!")
            if effectiveness > 1.0:
                self.text_list.append("It's super effective!")
            elif effectiveness < 1.0:
                self.text_list.append("It's not very effective...")
        else:
            self.text_list.append("It had no effect (Status move)!")

        self.player_damage_multiplier = 1.0
        self.player_defense_multiplier = 1.0
        self.strength_used_count = 0
        self.defense_used_count = 0
        self.stun_used_count = 0

        if self.enemy_pokemon['hp'] <= 0:
            self.text_list.append("You won!")
            
            enemy_lvl = self.enemy_pokemon.get('level', 1)

            xp_gain = enemy_lvl * 5  
            self.text_list.append(f"Received {xp_gain} XP!")

            p_name = self.player_pokemon['name']
            p_key = p_name.lower().replace(" ", "_").replace("-", "_")
            p_data = self.registry.get_pokemon(p_key)
            
            max_lvl_cap = 100
            evo_next = None
            
            if p_data:
                max_lvl_cap = getattr(p_data, 'max_level', 100)
                evo_next = getattr(p_data, 'evolution_next', None)

            self.player_pokemon['xp'] = self.player_pokemon.get('xp', 0) + xp_gain
            
            current_lvl = self.player_pokemon.get('level', 1)
            self.player_pokemon['max_xp'] = current_lvl * 10

            while self.player_pokemon['xp'] >= self.player_pokemon['max_xp']:
                
                current_lvl = self.player_pokemon.get('level', 1)

                if current_lvl < max_lvl_cap:
                    self.player_pokemon['xp'] -= self.player_pokemon['max_xp']
                    
                    self.player_pokemon['level'] = current_lvl + 1
                    
                    self.player_pokemon['max_xp'] = self.player_pokemon['level'] * 10

                    old_max_hp = self.player_pokemon['max_hp']
                    new_max_hp = self.player_pokemon['level'] * 10
                    self.player_pokemon['max_hp'] = new_max_hp

                    hp_difference = new_max_hp - old_max_hp
                    self.player_pokemon['hp'] += hp_difference
                    if self.player_pokemon['hp'] > new_max_hp:
                        self.player_pokemon['hp'] = new_max_hp
                    
                    self.text_list.append(f"{p_name} grew to Lv {self.player_pokemon['level']}!")
                    self.text_list.append(f"Max HP is now {new_max_hp}!")
                else:
                   
                    self.player_pokemon['xp'] = self.player_pokemon['max_xp']
                    
                    if evo_next:
                        self.text_list.append("Pokemon can be evolve")
                        self.player_pokemon['ready_to_evolve'] = True 
                    else:
                        self.text_list.append(f"{p_name} is max level!")
                    
                    break

            coin_reward = max(10, enemy_lvl * 10) 
            
            if self.game_manager and hasattr(self.game_manager, 'bag'):
                items = getattr(self.game_manager.bag, '_items_data', [])
                coin_found = False
                for item in items:
                    if item["name"] == "Coins":
                        item["count"] += coin_reward
                        coin_found = True
                        break
                if not coin_found:
                    items.append({
                        "name": "Coins",
                        "count": coin_reward,
                        "sprite_path": "ingame_ui/coin.png"
                    })
            
            self.text_list.append(f"You gained {coin_reward} coins!")

        else:
            self.enemy_turn()
            
        self.text_index = 0
            
        self.text_index = 0
    def use_item(self, key):
            if self.get_item_count(key) <= 0:
                self.text_list = [f"You don't have any {key}!", "Select an item..."]
                self.text_index = 0
                return

            if key == "Pokeball":
                self.consume_item(key)
                self.text_list = ["You threw a Pokeball..."]
                hp_ratio = self.enemy_pokemon['hp'] / self.enemy_pokemon['max_hp']
                
                if random.random() < (0.9 - (hp_ratio * 0.7)):
                    self.text_list.append("Gotcha! The Pokemon was caught!")
                    self.text_list.append("It has been sent to your Bag.")
                    getattr(self.game_manager.bag, '_monsters_data', []).append(self.enemy_pokemon)
                else:
                    self.text_list.append("It broke free!")
                    self.enemy_turn()

            elif key == "Strength":
                if self.strength_used_count >= 1:
                    self.text_list = ["Already active!", "Select an item..."]
                    self.text_index = 0
                    return
                self.consume_item(key)
                self.player_damage_multiplier = 2.0
                self.strength_used_count += 1
                self.text_list = ["Used Strength!", "Attack doubled!", "What will you do?"]

            elif key == "Defense":
                if self.defense_used_count >= 1:
                    self.text_list = ["Already active!", "Select an item..."]
                    self.text_index = 0
                    return
                self.consume_item(key)
                self.player_defense_multiplier = 2.0
                self.defense_used_count += 1
                self.text_list = ["Used Defense!", "Defense doubled!", "What will you do?"]

            elif key == "Stun":
                if self.stun_used_count >= 1:
                    self.text_list = ["Already active!", "Select an item..."]
                    self.text_index = 0
                    return
                self.consume_item(key)
                self.stun_duration = 2
                self.stun_used_count += 1
                self.text_list = ["Used Stun!", "Enemy stunned!", "What will you do?"]

            elif key == "Potion":
                self.consume_item(key)
                self.player_pokemon['hp'] = min(self.player_pokemon['max_hp'], self.player_pokemon['hp'] + 50)
                self.text_list = ["Used Potion!", "Healed 50 HP.", "What will you do?"]

            self.text_index = 0

    def run_click(self):
        self.text_list = ["You ran away safely!"]
        self.text_index = 0

    def enemy_turn(self):
        if not self.player_pokemon: return
        
        if self.stun_duration > 0:
            self.stun_duration -= 1
            self.text_list.append("The enemy is stunned and cannot move!")
            self.text_list.append("What will you do?")
            return

        enemy_moves = self.enemy_pokemon.get("moves", [])
        if enemy_moves:
            chosen_move = random.choice(enemy_moves)
        else:
            chosen_move = {"name": "Tackle", "power": 40, "type": "neutral"}

        move_name = chosen_move.get("name", "Attack")

        dmg, effectiveness = self.calculate_damage(self.enemy_pokemon, self.player_pokemon, chosen_move, is_player_attacking=False)
            
        self.player_pokemon['hp'] -= dmg
        if self.player_pokemon['hp'] < 0: self.player_pokemon['hp'] = 0

        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        for pkmn in monsters:
            if pkmn is self.player_pokemon:
                pkmn['hp'] = self.player_pokemon['hp']

        self.trigger_attack_animation(chosen_move, is_player_attacking=False)

        self.text_list.append(f"Enemy used {move_name}!")
        self.text_list.append(f"You took {dmg} damage.")
        
        if effectiveness > 1.0:
            self.text_list.append("It's super effective!")
        elif effectiveness < 1.0:
            self.text_list.append("It's not very effective...")

        if self.player_pokemon['hp'] <= 0: self.handle_player_faint()
        else: self.text_list.append("What will you do?")

    def handle_player_faint(self):
        self.text_list.append(f"{self.player_pokemon['name']} fainted!")
        monsters = getattr(self.game_manager.bag, '_monsters_data', [])
        
        can_continue = False
        for m in monsters:
            if m['hp'] > 0:
                can_continue = True
                break
        
        if not can_continue:
            self.player_pokemon = None
            self.player_sprite = None
            self.text_list.append("You have no more usable Pokemon!")
            self.text_list.append("You whited out...")
        else:
            self.text_list.append("Choose your next Pokemon!")
            self.show_switch_menu = True

    @override
    def update(self, dt: float):
        if self.player_sprite:
            self.player_sprite.update(dt)
        if self.enemy_sprite:
            self.enemy_sprite.update(dt)
        
        # Update FX Animations
        if self.active_animation:
            self.active_animation.update(dt)
            if self.active_animation.finished:
                self.active_animation = None
        
        # Update FX Animations
        if self.active_animation:
            self.active_animation.update(dt)
            if self.active_animation.finished:
                self.active_animation = None
        
        # Process Animation Queue
        if self.active_animation is None and len(self.animation_queue) > 0:
            self.active_animation = self.animation_queue.pop(0)

        # Update UI: Switch Menu
        if self.show_switch_menu:
            self.switch_close_btn.update(dt)
            monsters = getattr(self.game_manager.bag, '_monsters_data', [])
            total_pages = math.ceil(len(monsters) / self.switch_items_per_page)
            if total_pages > 1:
                self.switch_prev_btn.update(dt)
                self.switch_next_btn.update(dt)
            
            if input_manager.mouse_released(1):
                 base_x, base_y = 320, 220
                 start_index = self.current_switch_page * self.switch_items_per_page
                 end_index = start_index + self.switch_items_per_page
                 page_monsters = monsters[start_index:end_index]
                 for i, pkmn in enumerate(page_monsters):
                     col = 0 if i < 6 else 1
                     row = i % 6
                     x = base_x + (col * 320)
                     y = base_y + (row * 60)
                     rect = pg.Rect(x, y, 200, 50) 
                     if rect.collidepoint(pg.mouse.get_pos()):
                         self.attempt_switch(pkmn)
            return

        # Update UI: Battle Menus
        current_text = self.text_list[self.text_index] if self.text_list and self.text_index < len(self.text_list) else ""
        
        if current_text == "What will you do?":
            self.attack_button.update(dt)
            self.item_button.update(dt)
            self.switch_button.update(dt)
            self.run_button.update(dt)
            
        elif current_text == "Select a move...":
            self.move_btn_1.update(dt)
            self.move_btn_2.update(dt)
            self.move_btn_3.update(dt)
            self.move_btn_4.update(dt)
            self.back_button.update(dt)
            
        elif current_text == "Select an item...":
            self.item_btn_potion.update(dt)
            self.item_btn_strength.update(dt)
            self.item_btn_defense.update(dt)
            self.item_btn_stun.update(dt)
            self.back_button.update(dt)
        
        # Handle Dialogue/Turn Progression
        if input_manager.key_pressed(pg.K_SPACE):
            if self.text_index < len(self.text_list) - 1:
                self.text_index += 1
            else:
                last_msg = self.text_list[-1]
                # Check for specific ending messages to close the scene
                if last_msg in ["You won!", "You ran away safely!", "Escaped safely.", "You whited out...", "It has been sent to your Bag.", "You have no usable Pokemon!"] or "coins!" in last_msg:
                    scene_manager.change_scene("game")

    def draw_health_box(self, screen, pokemon, x, y, is_player):
        # --- CONFIGURATION ---
        box_width = 260
        box_height = 80  # SAME HEIGHT for both now
        bg_color = (250, 250, 250)
        border_color = (50, 50, 50)
        
        # 1. Draw The Container Box
        # Shadow
        pg.draw.rect(screen, (0,0,0, 100), (x + 4, y + 4, box_width, box_height), border_radius=8)
        # Main Box
        pg.draw.rect(screen, bg_color, (x, y, box_width, box_height), border_radius=8)
        # Border
        pg.draw.rect(screen, border_color, (x, y, box_width, box_height), 3, border_radius=8)

        # 2. Text Content (Name & Level)
        # Name
        name_surf = self.font.render(pokemon['name'], True, (0, 0, 0))
        screen.blit(name_surf, (x + 15, y + 8))
        
        # Level
        lvl_str = f"Lv{pokemon.get('level', 1)}"
        lvl_surf = self.font.render(lvl_str, True, (0, 0, 0))
        screen.blit(lvl_surf, (x + box_width - lvl_surf.get_width() - 15, y + 8))

        # 3. HP Bar Settings
        bar_x = x + 15
        bar_y = y + 38  # Moved up slightly to fit everything vertically
        bar_w = 230
        bar_h = 10      # Slightly thinner for a cleaner look
        
        current_hp = max(0, pokemon['hp'])
        max_hp = pokemon['max_hp']
        if max_hp == 0: max_hp = 1
        hp_ratio = current_hp / max_hp
        
        if hp_ratio > 0.5: hp_color = (60, 220, 100)    # Green
        elif hp_ratio > 0.2: hp_color = (240, 200, 40)  # Yellow
        else: hp_color = (240, 60, 60)                  # Red

        # Draw HP Bar
        pg.draw.rect(screen, (80, 80, 80), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
        pg.draw.rect(screen, hp_color, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h), border_radius=4)
        
        # Draw HP Text
        hp_str = f"{int(current_hp)}/{max_hp}"
        hp_surf = self.hp_font.render(hp_str, True, (50, 50, 50))
        screen.blit(hp_surf, (x + 15, y + 50)) # Tucked closer below the HP bar

        # 4. XP Bar (Player Only)
        if is_player:
            xp_bar_y = y + 68 # Positioned near the bottom of the box
            xp_bar_h = 4      # Thin bar
            
            # XP Background
            pg.draw.rect(screen, (200, 200, 200), (bar_x, xp_bar_y, bar_w, xp_bar_h), border_radius=2)
            
            curr_xp = pokemon.get('xp', 0)
            mx_xp = pokemon.get('max_xp', 100)
            if mx_xp == 0: mx_xp = 1
            xp_ratio = min(1.0, curr_xp / mx_xp)
            
            # XP Fill
            pg.draw.rect(screen, (60, 160, 240), (bar_x, xp_bar_y, int(bar_w * xp_ratio), xp_bar_h), border_radius=2)
    @override
    def draw(self, screen: pg.Surface) -> None:
        self.background.draw(screen)
        
        # Draw Sprites
        if self.enemy_pokemon and self.enemy_sprite: 
            self.enemy_sprite.draw(screen)
        if self.player_pokemon and self.player_sprite: 
            self.player_sprite.draw(screen)
        if self.active_animation:
            self.active_animation.draw(screen)
        
        # --- DRAW HEALTH BARS (UPDATED COORDINATES) ---
        # Both are now placed at y=50 for perfect alignment
        if self.enemy_pokemon: 
            # Enemy on the Right (keeping your X=750)
            self.draw_health_box(screen, self.enemy_pokemon, 750, 60, False)
            
        if self.player_pokemon: 
            # Player on the Left (adjusted to X=50 for symmetry, or keep 175 if preferred)
            self.draw_health_box(screen, self.player_pokemon, 175, 60, True)
        # ----------------------------------------------
            
        # Draw UI Panel
        panel_y = GameSettings.SCREEN_HEIGHT - 220
        screen.blit(self.ui_panel, (20, panel_y))
        
        # Draw Text/Dialogue
        current_text = ""
        if self.text_list and self.text_index < len(self.text_list):
            current_text = self.text_list[self.text_index]
            txt_surf = self.font.render(current_text, True, (0, 0, 0))
            screen.blit(txt_surf, (80, panel_y + 40))
            
            if current_text not in ["What will you do?", "Select a move...", "Select an item..."] and not self.show_switch_menu:
                screen.blit(self.font.render("Press SPACE to continue...", True, (0,0,0)), (800, panel_y + 150))
            
        # Draw Switch Menu
        if self.show_switch_menu:
            screen.blit(self.dark_surface, (0, 0))
            self.backpack_bg.draw(screen)
            self.switch_close_btn.draw(screen)
            screen.blit(self.font.render("SWITCH POKEMON", True, (255, 255, 255)), (520, 180))
            
            monsters = getattr(self.game_manager.bag, '_monsters_data', [])
            start_index = self.current_switch_page * self.switch_items_per_page
            end_index = start_index + self.switch_items_per_page
            page_monsters = monsters[start_index:end_index]
            
            base_x, base_y = 320, 220
            
            for i, pkmn in enumerate(page_monsters):
                col = 0 if i < 6 else 1
                row = i % 6
                panel_x = base_x + (col * 320)
                y = base_y + (row * 60)
                
                # Draw Pokemon Item Banner
                pokemon_border = pg.image.load("assets/images/UI/raw/UI_Flat_Banner03a.png").convert_alpha()
                pokemon_border = pg.transform.scale(pokemon_border,(200,60))
                screen.blit(pokemon_border,(panel_x, y+10))

                try:
                    sprite = Sprite(pkmn["sprite_path"], (60,60))
                    sprite.update_pos(Position(panel_x + 5, y))
                    sprite.draw(screen)
                except Exception: pass

                name_surf = self.hp_font.render(f"{pkmn['name']} Lv{pkmn['level']}", True, (0,0,0))
                screen.blit(name_surf, (panel_x + 60, y +15))

                hp_ratio = pkmn["hp"] / pkmn["max_hp"]
                pg.draw.rect(screen, (255,0,0), (panel_x + 60, y + 33, 120, 10))
                pg.draw.rect(screen, (0,255,0), (panel_x + 60, y + 33, int(120 * hp_ratio), 10))
                hp_left = self.hp_font.render(f"{pkmn['hp']}/{pkmn['max_hp']}", True, (0,0,0))
                screen.blit(hp_left, (panel_x + 100, y +33))

            total_pages = math.ceil(len(monsters) / self.switch_items_per_page)
            if total_pages > 1:
                self.switch_prev_btn.draw(screen)
                self.switch_next_btn.draw(screen)
                
                screen.blit(self.btn_font.render("Prev", True, (0,0,0)), (385, 602))
                screen.blit(self.btn_font.render("Next", True, (0,0,0)), (865, 602))
                
                page_info = f"Page {self.current_switch_page + 1} / {total_pages}"
                info_surf = self.font.render(page_info, True, (255, 255, 255))
                screen.blit(info_surf, (570, 600))

        # Draw Battle Menus
        elif current_text == "What will you do?":
            self.attack_button.draw(screen)
            self.item_button.draw(screen)
            self.switch_button.draw(screen)
            self.run_button.draw(screen)
            
            screen.blit(self.font.render("Attack", True, (0,0,0)), (545, 545))
            screen.blit(self.font.render("Bag", True, (0,0,0)), (760, 545))
            screen.blit(self.font.render("Switch", True, (0,0,0)), (545, 605))
            screen.blit(self.font.render("Run", True, (0,0,0)), (760, 605))

        elif current_text == "Select a move...":
            self.move_btn_1.draw(screen)
            self.move_btn_2.draw(screen)
            self.move_btn_3.draw(screen)
            self.move_btn_4.draw(screen)
            self.back_button.draw(screen)

            moves = self.player_pokemon.get("moves", [])
            
            def draw_btn_text(text, x, y):
                surf = self.font.render(text, True, (0,0,0))
                screen.blit(surf, (x + 20, y + 15))

            m_y1 = (GameSettings.SCREEN_HEIGHT - 180) - 10
            m_y2 = (GameSettings.SCREEN_HEIGHT - 180) + 50
            
            m1 = moves[0]["name"] if len(moves) > 0 else "-"
            m2 = moves[1]["name"] if len(moves) > 1 else "-"
            m3 = moves[2]["name"] if len(moves) > 2 else "-"
            m4 = moves[3]["name"] if len(moves) > 3 else "-"

            draw_btn_text(m1, 500, m_y1)
            draw_btn_text(m2, 700, m_y1)
            draw_btn_text(m3, 500, m_y2)
            draw_btn_text(m4, 700, m_y2)
            draw_btn_text("Back", 900, m_y1 + 30)

        elif current_text == "Select an item...":
            self.item_btn_potion.draw(screen)
            self.item_btn_strength.draw(screen)
            self.item_btn_defense.draw(screen)
            self.item_btn_stun.draw(screen)
            self.back_button.draw(screen)
            
            def draw_item_text(text, count, x, y):
                surf = self.font.render(f"{text} ({count})", True, (0,0,0))
                screen.blit(surf, (x + 10, y + 15))

            i_y1 = (GameSettings.SCREEN_HEIGHT - 180) - 10
            i_y2 = (GameSettings.SCREEN_HEIGHT - 180) + 50
            
            draw_item_text("Potion", self.get_item_count("Potion"), 500, i_y1)
            draw_item_text("Strength", self.get_item_count("Strength"), 700, i_y1)
            draw_item_text("Defense", self.get_item_count("Defense"), 500, i_y2)
            draw_item_text("Stun", self.get_item_count("Stun"), 700, i_y2)
            
            screen.blit(self.font.render("Back", True, (0,0,0)), (900 + 20, i_y1 + 30 + 15))
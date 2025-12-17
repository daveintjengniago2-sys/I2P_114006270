from __future__ import annotations
import json, os, random
import pygame as pg
from typing import TYPE_CHECKING, Any

from src.utils import Logger, GameSettings, Position, Teleport
from src.core.services import scene_manager

if TYPE_CHECKING:
    from src.maps.map import Map
    from src.entities.player import Player
    from src.entities.enemy_trainer import EnemyTrainer
    from src.entities.shop_keeper import Shop 
    from src.entities.npc import ShopKeeper
    from src.entities.evolve import Evolver
    from src.entities.doctor import Doctor
    from src.data.bag import Bag

class GameManager:
    # Entities
    player: Player | None
    enemy_trainers: dict[str, list[EnemyTrainer]]
    
    # Shops and NPCs
    infinite_sellers: dict[str, list[Shop]]
    limited_shopkeepers: dict[str, list[ShopKeeper]]
    
    # Evolvers and Doctors
    evolvers: dict[str, list[Evolver]] 
    doctors: dict[str, list[Doctor]]
    bag: "Bag"
    
    # Map properties
    current_map_key: str
    maps: dict[str, Map]
    
    # Changing Scene properties
    should_change_scene: bool
    next_map: str
    next_map_pos: Position | None 
    
    def __init__(self, maps: dict[str, Map], start_map: str, 
                 player: Player | None,
                 enemy_trainers: dict[str, list[EnemyTrainer]], 
                 infinite_sellers: dict[str, list[Shop]] | None = None,
                 limited_shopkeepers: dict[str, list[ShopKeeper]] | None = None,
                 evolvers: dict[str, list[Evolver]] | None = None,
                 doctors: dict[str, list[Doctor]] | None = None, # Added doctors here
                 bag: Bag | None = None):
                     
        from src.data.bag import Bag
        # Game Properties
        self.maps = maps
        self.current_map_key = start_map
        self.player = player
        self.enemy_trainers = enemy_trainers
        
        self.infinite_sellers = infinite_sellers if infinite_sellers is not None else {}
        self.limited_shopkeepers = limited_shopkeepers if limited_shopkeepers is not None else {}
        self.evolvers = evolvers if evolvers is not None else {}
        self.doctors = doctors if doctors is not None else {} # Fixed: Initialize doctors
        
        self.bag = bag if bag is not None else Bag([], [])
        
        self.should_change_scene = False
        self.next_map = ""
        self.next_map_pos = None 
    
    @property
    def current_map(self) -> Map:
        return self.maps[self.current_map_key]

    @property
    def current_shop_keepers(self) -> list[Any]:
        infinite = self.infinite_sellers.get(self.current_map_key, [])
        limited = self.limited_shopkeepers.get(self.current_map_key, [])
        return infinite + limited
    
    @property
    def current_evolvers(self) -> list[Evolver]:
        return self.evolvers.get(self.current_map_key, [])

    @property
    def current_doctors(self) -> list[Doctor]:
        return self.doctors.get(self.current_map_key, [])
        
    @property
    def current_enemy_trainers(self) -> list[EnemyTrainer]:
        return self.enemy_trainers.get(self.current_map_key, [])
            
    def switch_map(self, target: str, target_pos: Position | None = None) -> None:
        if target not in self.maps:
            Logger.warning(f"Map '{target}' not loaded; cannot switch.")
            return
        
        self.next_map = target
        self.next_map_pos = target_pos
        self.should_change_scene = True
            
    def try_switch_map(self) -> None:
        if self.should_change_scene:
            self.current_map_key = self.next_map
            self.next_map = ""
            self.should_change_scene = False
            
            if self.player:
                if self.next_map_pos:
                    self.player.position = self.next_map_pos.copy()
                    self.player.animation.update_pos(self.player.position)
                    self.next_map_pos = None 
                else:
                    self.player.position = self.maps[self.current_map_key].spawn.copy()
                    self.player.animation.update_pos(self.player.position)
            
    def check_collision(self, rect: pg.Rect) -> bool:
        if self.maps[self.current_map_key].check_collision(rect):
            return True
        
        # Check collision for all interactive entities
        all_entities = (self.current_enemy_trainers + 
                        self.current_shop_keepers + 
                        self.current_evolvers +
                        self.current_doctors) # Fixed: Added doctors to collision check
        
        for entity in all_entities:
            if rect.colliderect(entity.animation.rect):
                return True
                    
        return False

    def check_encounter(self, rect: pg.Rect) -> None:
        if self.maps[self.current_map_key].check_danger_bush(rect):
            if random.random() < 0.05:
                Logger.info("Wild Pokemon Appeared! Switching to Battle Scene.")
                scene_manager.change_scene("bush_battle")
                if "bush_battle" in scene_manager._scenes:
                    scene_manager._scenes["bush_battle"].setup_battle(self)

    def save(self, path: str) -> None:
        try:
            with open(path, "w") as f:
                json.dump(self.to_dict(), f, indent=2)
            Logger.info(f"Game saved to {path}")
        except Exception as e:
            Logger.warning(f"Failed to save game: {e}")
             
    @classmethod
    def load(cls, path: str) -> "GameManager | None":
        if not os.path.exists(path):
            Logger.error(f"No file found: {path}, ignoring load function")
            return None

        with open(path, "r") as f:
            data = json.load(f)
        return cls.from_dict(data)

    def to_dict(self) -> dict[str, object]:
        map_blocks: list[dict[str, object]] = []
        for key, m in self.maps.items():
            block = m.to_dict()
            block["enemy_trainers"] = [t.to_dict() for t in self.enemy_trainers.get(key, [])]
            block["sellers"] = [s.to_dict() for s in self.infinite_sellers.get(key, [])]
            block["shop_keepers"] = [s.to_dict() for s in self.limited_shopkeepers.get(key, [])]
            
            block["evolver"] = [e.to_dict() for e in self.evolvers.get(key, [])] 
            # Fixed: Use self.doctors instead of self.evolvers
            block["doctors"] = [d.to_dict() for d in self.doctors.get(key, [])] 
            map_blocks.append(block)
            
        return {
            "map": map_blocks,
            "current_map": self.current_map_key,
            "player": self.player.to_dict() if self.player is not None else None,
            "bag": self.bag.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "GameManager":
        from src.maps.map import Map
        from src.entities.player import Player
        from src.entities.enemy_trainer import EnemyTrainer
        from src.entities.shop_keeper import Shop
        from src.entities.npc import ShopKeeper
        from src.entities.evolve import Evolver
        from src.entities.doctor import Doctor
        from src.data.bag import Bag
        
        Logger.info("Loading maps")
        maps_data = data["map"]
        maps: dict[str, Map] = {entry["path"]: Map.from_dict(entry) for entry in maps_data}
            
        current_map = data["current_map"]
        trainers: dict[str, list[EnemyTrainer]] = {}
        infinite_sellers: dict[str, list[Shop]] = {}
        limited_npcs: dict[str, list[ShopKeeper]] = {} 
        evolvers: dict[str, list[Evolver]] = {}    
        doctors: dict[str, list[Doctor]] = {} # Fixed: typo 'doctos' -> 'doctors'

        gm = cls(
            maps, current_map, None, trainers,
            infinite_sellers=infinite_sellers,
            limited_shopkeepers=limited_npcs,
            evolvers=evolvers,
            doctors=doctors, # Fixed: Pass doctors to constructor
            bag=None
        )
        gm.current_map_key = current_map
        
        Logger.info("Loading entities")
        for m in data["map"]:
            path = m["path"]
            
            gm.enemy_trainers[path] = [EnemyTrainer.from_dict(t, gm) for t in m.get("enemy_trainers", [])]
            gm.infinite_sellers[path] = [Shop.from_dict(s, gm) for s in m.get("sellers", [])]
            gm.limited_shopkeepers[path] = [ShopKeeper.from_dict(s, gm) for s in m.get("shop_keepers", [])]
            
            gm.evolvers[path] = [Evolver.from_dict(e, gm) for e in m.get("evolver", [])] 
            gm.doctors[path] = [Doctor.from_dict(d,gm) for d in m.get("doctors" , [])]
         
        Logger.info("Loading Player")
        if data.get("player"):
            gm.player = Player.from_dict(data["player"], gm)
        
        from src.data.bag import Bag as _Bag
        gm.bag = Bag.from_dict(data.get("bag", {})) if data.get("bag") else _Bag([], [])

        return gm
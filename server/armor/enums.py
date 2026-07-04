"""Armor domain enums for Destiny 2 armor generation and search."""

from enum import Enum


class ArmorArchetype(Enum):
    Paragon = "paragon"
    Gunner = "gunner"
    Specialist = "specialist"
    Grenaider = "grenadier"
    Bulwark = "bulwark"
    Brawler = "brawler"


class ArmorPieceType(Enum):
    Helmet = "helmet"
    Gauntlets = "gauntlets"
    Chest = "chest"
    Leg = "leg"
    ClassItem = "class"


class StatName(Enum):
    Health = "health"
    Melee = "melee"
    Grenade = "grenade"
    Super = "super"
    Class = "class"
    Weapons = "weapons"


class ArmorTier(Enum):
    Five = 5
    Four = 4
    Three = 3
    Two = 2
    One = 1


class StatTuning(Enum):
    Focus = "focus"
    Balanced = "balanced"

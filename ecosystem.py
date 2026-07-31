#!/usr/bin/env python3
"""ASCII Ecosystem — a tiny artificial-life sandbox that runs in your terminal.

Creatures wander a grid, hunt for food, spend energy, reproduce with mutated
genes when they thrive, and die when they starve. Each one also has a real
life cycle: born as an undersized juvenile, growing into a full-strength
adult, and eventually slowing down as an elder. Watch traits like speed and
vision drift across generations as natural selection plays out live.

No external dependencies — just stdlib + ANSI escape codes.
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
from dataclasses import dataclass, field

# --- terminal helpers -------------------------------------------------

CLEAR = "\x1b[H\x1b[J"
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"


def enable_ansi_on_windows() -> None:
    if os.name == "nt":
        os.system("")  # makes Windows console honor ANSI escape codes


def fg(code: int) -> str:
    return f"\x1b[38;5;{code}m"


# --- simulation model ---------------------------------------------------

FOOD_CHAR = "."
FOOD_COLOR = 40  # green

GENE_COLOR_RANGE = (52, 231)  # broad slice of the 256-color palette

# Life stages, defined by age in ticks.
MATURITY_AGE = 15   # below this: juvenile, undersized and can't reproduce
ELDER_AGE = 70      # above this: elder, senescence kicks in


@dataclass
class Creature:
    x: int
    y: int
    energy: float
    speed: int          # tiles it can move per tick, at full adult strength (1-4)
    vision: int          # radius it can sense food, at full adult strength (1-8)
    color: int           # ANSI 256-color code, inherited/mutated
    age: int = 0
    children: int = 0

    def stage(self) -> str:
        if self.age < MATURITY_AGE:
            return "juvenile"
        if self.age > ELDER_AGE:
            return "elder"
        return "adult"

    def growth_factor(self) -> float:
        """0.4..1.0 while growing up, 1.0 as an adult, easing down as an elder."""
        stage = self.stage()
        if stage == "juvenile":
            return 0.4 + 0.6 * (self.age / MATURITY_AGE)
        if stage == "elder":
            years_old = self.age - ELDER_AGE
            return max(0.5, 1.0 - years_old * 0.01)
        return 1.0

    def effective_speed(self) -> int:
        return max(1, round(self.speed * self.growth_factor()))

    def effective_vision(self) -> int:
        return max(1, round(self.vision * self.growth_factor()))

    def can_reproduce(self) -> bool:
        return self.stage() != "juvenile"

    def symbol(self) -> str:
        stage = self.stage()
        if stage == "juvenile":
            return "v"
        if stage == "elder":
            return "*" if self.energy > 15 else "x"
        return "@" if self.energy > 15 else "o"


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def mutate_gene(value: int, lo: int, hi: int, spread: int) -> int:
    return clamp(value + random.randint(-spread, spread), lo, hi)


class World:
    def __init__(self, width: int, height: int, start_pop: int, food_rate: float):
        self.width = width
        self.height = height
        self.food_rate = food_rate
        self.food: set[tuple[int, int]] = set()
        self.creatures: list[Creature] = []
        self.tick = 0
        self.generation_births = 0
        self.total_deaths = 0

        for _ in range(start_pop):
            self.creatures.append(
                Creature(
                    x=random.randrange(width),
                    y=random.randrange(height),
                    energy=10,
                    speed=random.randint(1, 2),
                    vision=random.randint(1, 3),
                    color=random.randint(*GENE_COLOR_RANGE),
                )
            )

    def spawn_food(self) -> None:
        target = int(self.width * self.height * self.food_rate)
        while len(self.food) < target:
            self.food.add((random.randrange(self.width), random.randrange(self.height)))

    def nearest_food(self, c: Creature, vision: int):
        best = None
        best_d = vision + 1
        for fx, fy in self.food:
            d = abs(fx - c.x) + abs(fy - c.y)
            if d < best_d:
                best_d = d
                best = (fx, fy)
        return best

    def step(self) -> None:
        self.tick += 1
        self.spawn_food()
        newborns: list[Creature] = []

        for c in self.creatures:
            c.age += 1
            speed = c.effective_speed()
            vision = c.effective_vision()
            # Juveniles are cheap to run (still small); elders cost a little
            # extra to keep going (frailty).
            metabolism_scale = 0.7 if c.stage() == "juvenile" else (1.15 if c.stage() == "elder" else 1.0)
            c.energy -= (0.5 + speed * 0.15 + vision * 0.05) * metabolism_scale

            target = self.nearest_food(c, vision)
            moves_left = speed
            if target:
                tx, ty = target
                while moves_left > 0 and (c.x, c.y) != (tx, ty):
                    if c.x != tx:
                        c.x += 1 if tx > c.x else -1
                    elif c.y != ty:
                        c.y += 1 if ty > c.y else -1
                    moves_left -= 1
            else:
                for _ in range(moves_left):
                    c.x = clamp(c.x + random.choice([-1, 0, 1]), 0, self.width - 1)
                    c.y = clamp(c.y + random.choice([-1, 0, 1]), 0, self.height - 1)

            if (c.x, c.y) in self.food:
                self.food.discard((c.x, c.y))
                c.energy += 8

            if c.can_reproduce() and c.energy >= 20 and random.random() < 0.35:
                c.energy -= 9
                c.children += 1
                newborns.append(
                    Creature(
                        x=clamp(c.x + random.randint(-1, 1), 0, self.width - 1),
                        y=clamp(c.y + random.randint(-1, 1), 0, self.height - 1),
                        energy=6,  # newborns start small and undernourished
                        speed=mutate_gene(c.speed, 1, 4, 1),
                        vision=mutate_gene(c.vision, 1, 8, 1),
                        color=mutate_gene(c.color, *GENE_COLOR_RANGE, 6),
                    )
                )

        before = len(self.creatures)
        self.creatures = [c for c in self.creatures if c.energy > 0]
        self.total_deaths += before - len(self.creatures)
        self.creatures.extend(newborns)
        self.generation_births += len(newborns)

    def render(self) -> str:
        grid = [[" "] * self.width for _ in range(self.height)]
        colors = [[None] * self.width for _ in range(self.height)]

        for fx, fy in self.food:
            grid[fy][fx] = FOOD_CHAR
            colors[fy][fx] = FOOD_COLOR

        for c in self.creatures:
            grid[c.y][c.x] = c.symbol()
            colors[c.y][c.x] = c.color

        lines = []
        for y in range(self.height):
            row = []
            for x in range(self.width):
                ch = grid[y][x]
                if ch == " ":
                    row.append(" ")
                else:
                    row.append(f"{fg(colors[y][x])}{ch}{RESET}")
            lines.append("".join(row))

        pop = len(self.creatures)
        avg_speed = sum(c.speed for c in self.creatures) / pop if pop else 0
        avg_vision = sum(c.vision for c in self.creatures) / pop if pop else 0
        juveniles = sum(1 for c in self.creatures if c.stage() == "juvenile")
        adults = sum(1 for c in self.creatures if c.stage() == "adult")
        elders = sum(1 for c in self.creatures if c.stage() == "elder")
        stats = (
            f"tick {self.tick:5d}  |  pop {pop:4d} (v{juveniles} o{adults} *{elders})  |  "
            f"food {len(self.food):4d}  |  avg speed {avg_speed:4.2f}  |  avg vision {avg_vision:4.2f}  |  "
            f"births {self.generation_births:5d}  |  deaths {self.total_deaths:5d}"
        )
        border = "+" + "-" * self.width + "+"
        body = "\n".join("|" + line + "|" for line in lines)
        return f"{stats}\n{border}\n{body}\n{border}\n(Ctrl+C to stop)"


def main() -> None:
    parser = argparse.ArgumentParser(description="ASCII Ecosystem — evolving creatures in your terminal")
    parser.add_argument("--width", type=int, default=60)
    parser.add_argument("--height", type=int, default=24)
    parser.add_argument("--pop", type=int, default=20, help="starting population")
    parser.add_argument("--food-rate", type=float, default=0.08, help="fraction of tiles kept stocked with food")
    parser.add_argument("--fps", type=float, default=12.0, help="frames per second")
    parser.add_argument("--seed", type=int, default=None, help="random seed for reproducible runs")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    enable_ansi_on_windows()
    world = World(args.width, args.height, args.pop, args.food_rate)

    try:
        sys.stdout.write(HIDE_CURSOR)
        while True:
            world.step()
            sys.stdout.write(CLEAR + world.render() + "\n")
            sys.stdout.flush()
            if not world.creatures:
                print("\nEveryone died out. Extinction at tick", world.tick)
                break
            time.sleep(1.0 / args.fps)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(SHOW_CURSOR + RESET + "\n")


if __name__ == "__main__":
    main()

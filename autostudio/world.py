"""A colourful outdoor set for AutoToon Studio: grass, hills, trees, clouds and sky."""

from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from .common import (
    add_cone,
    add_cylinder,
    add_ico_sphere,
    add_plane,
    add_sphere,
    get_collection,
    make_material,
    set_socket,
)

GROUND_SIZE = 120.0
CLEAR_RADIUS = 2.0


def _try_set(node: bpy.types.Node, **values) -> None:
    """Assign node properties that may not exist in every Blender version."""
    for name, value in values.items():
        try:
            setattr(node, name, value)
        except (AttributeError, TypeError, ValueError):
            pass


def _build_materials() -> dict[str, bpy.types.Material]:
    return {
        "ground": make_material("AutoToon_Grass", (0.24, 0.60, 0.22), roughness=0.90),
        "grass": make_material("AutoToon_GrassBlade", (0.30, 0.70, 0.26), roughness=0.85),
        "hill": make_material("AutoToon_Hill", (0.20, 0.50, 0.24), roughness=0.95),
        "hill_far": make_material("AutoToon_HillFar", (0.26, 0.55, 0.34), roughness=0.95),
        "trunk": make_material("AutoToon_Trunk", (0.34, 0.20, 0.11), roughness=0.80),
        "leaf": make_material("AutoToon_Leaves", (0.13, 0.52, 0.22), roughness=0.75),
        "leaf_light": make_material("AutoToon_LeavesLight", (0.30, 0.68, 0.26), roughness=0.75),
        "cloud": make_material("AutoToon_Cloud", (0.97, 0.98, 1.00), roughness=1.0),
        "flower_pink": make_material("AutoToon_FlowerPink", (1.00, 0.42, 0.66), roughness=0.60),
        "flower_yellow": make_material("AutoToon_FlowerYellow", (1.00, 0.86, 0.24), roughness=0.60),
        "flower_white": make_material("AutoToon_FlowerWhite", (0.98, 0.98, 0.96), roughness=0.60),
        "stem": make_material("AutoToon_Stem", (0.22, 0.55, 0.20), roughness=0.85),
    }


def _build_sky(sun_elevation_deg: float, sun_rotation_deg: float) -> bpy.types.World:
    world = bpy.data.worlds.get("AutoToon_Sky")
    if world is None:
        world = bpy.data.worlds.new("AutoToon_Sky")
    bpy.context.scene.world = world
    world.use_nodes = True

    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    background = nodes.new("ShaderNodeBackground")
    sky = nodes.new("ShaderNodeTexSky")
    output = nodes.new("ShaderNodeOutputWorld")

    _try_set(
        sky,
        sky_type="NISHITA",
        sun_elevation=math.radians(sun_elevation_deg),
        sun_rotation=math.radians(sun_rotation_deg),
        sun_disc=False,
        sun_size=math.radians(1.0),
        altitude=120.0,
        air_density=1.0,
        dust_density=1.2,
        ozone_density=1.0,
    )
    _try_set(background, strength=0.85)

    links.new(sky.outputs["Color"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])
    return world


def _add_tree(collection, materials, rng: random.Random, x: float, y: float, scale: float) -> None:
    trunk_height = 1.25 * scale
    add_cylinder(
        "Tree_Trunk",
        (x, y, trunk_height / 2.0),
        radius=0.17 * scale,
        depth=trunk_height,
        vertices=16,
        material=materials["trunk"],
        collection=collection,
        bevel=0.03 * scale,
    )
    canopy = trunk_height * 0.95
    for index, (dx, dy, dz, size) in enumerate(
        (
            (0.0, 0.0, canopy, 0.62),
            (0.32, 0.14, canopy * 0.82, 0.46),
            (-0.30, -0.10, canopy * 0.86, 0.44),
        )
    ):
        add_ico_sphere(
            f"Tree_Leaves_{index}",
            (x + dx * scale, y + dy * scale, dz * scale + trunk_height * 0.25),
            radius=size * scale,
            subdivisions=2,
            material=materials["leaf"] if index % 2 == 0 else materials["leaf_light"],
            collection=collection,
        )
    # A few extra clumps keep the silhouette soft rather than perfectly round.
    for index in range(2):
        angle = rng.uniform(0.0, math.tau)
        radius = rng.uniform(0.25, 0.42) * scale
        add_ico_sphere(
            f"Tree_LeavesExtra_{index}",
            (
                x + math.cos(angle) * radius,
                y + math.sin(angle) * radius,
                trunk_height + canopy * rng.uniform(0.55, 0.85),
            ),
            radius=rng.uniform(0.28, 0.40) * scale,
            subdivisions=1,
            material=materials["leaf_light"],
            collection=collection,
        )


def _add_cloud(collection, materials, rng: random.Random, center: Vector, scale: float) -> None:
    for index in range(5):
        offset = Vector(
            (
                rng.uniform(-1.6, 1.6) * scale,
                rng.uniform(-0.8, 0.8) * scale,
                rng.uniform(-0.25, 0.45) * scale,
            )
        )
        add_sphere(
            f"Cloud_{index}",
            center + offset,
            radius=rng.uniform(0.75, 1.35) * scale,
            material=materials["cloud"],
            collection=collection,
            segments=24,
            rings=12,
        )


def build_world(collection_name: str = "AutoToon_World", seed: int = 7) -> dict:
    """Build the outdoor environment and return the objects other modules may need."""
    rng = random.Random(seed)
    collection = get_collection(collection_name)
    materials = _build_materials()

    ground = add_plane("Ground", (0.0, 0.0, 0.0), GROUND_SIZE, materials["ground"], collection)

    for index, (x, y, radius, height, material_key) in enumerate(
        (
            (-11.0, 17.0, 8.0, 3.4, "hill"),
            (12.0, 21.0, 10.0, 4.2, "hill"),
            (-22.0, 26.0, 12.0, 5.0, "hill_far"),
            (24.0, 28.0, 13.0, 4.6, "hill_far"),
        )
    ):
        add_sphere(
            f"Hill_{index}",
            (x, y, -height * 0.45),
            radius=radius,
            scale=(1.25, 0.85, height / radius),
            material=materials[material_key],
            collection=collection,
            segments=32,
            rings=16,
        )

    tree_positions = (
        (-5.6, 3.6, 1.00),
        (4.8, 5.2, 0.86),
        (-8.4, 8.2, 1.18),
        (9.2, 3.0, 0.94),
        (-2.8, 12.0, 1.30),
        (12.5, 9.5, 1.10),
        (-14.0, 13.0, 1.25),
    )
    for x, y, scale in tree_positions:
        _add_tree(collection, materials, rng, x, y, scale)

    blade_count = 90
    for index in range(blade_count):
        angle = rng.uniform(0.0, math.tau)
        distance = rng.uniform(CLEAR_RADIUS + 0.2, 16.0)
        x, y = math.cos(angle) * distance, math.sin(angle) * distance
        height = rng.uniform(0.16, 0.34)
        add_cone(
            f"GrassBlade_{index}",
            (x, y, height / 2.0),
            radius=rng.uniform(0.02, 0.045),
            depth=height,
            vertices=5,
            rotation=(rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), rng.uniform(0.0, math.tau)),
            material=materials["grass"],
            collection=collection,
        )

    flower_materials = ("flower_pink", "flower_yellow", "flower_white")
    for index in range(14):
        angle = rng.uniform(0.0, math.tau)
        distance = rng.uniform(CLEAR_RADIUS + 0.6, 11.0)
        x, y = math.cos(angle) * distance, math.sin(angle) * distance
        stem_height = rng.uniform(0.12, 0.22)
        add_cylinder(
            f"Flower_Stem_{index}",
            (x, y, stem_height / 2.0),
            radius=0.012,
            depth=stem_height,
            vertices=6,
            material=materials["stem"],
            collection=collection,
        )
        add_sphere(
            f"Flower_Head_{index}",
            (x, y, stem_height + 0.03),
            radius=rng.uniform(0.045, 0.075),
            material=materials[flower_materials[index % len(flower_materials)]],
            collection=collection,
            segments=16,
            rings=8,
        )

    for index, (x, y, z, scale) in enumerate(
        (
            (-9.0, 18.0, 8.0, 1.0),
            (7.0, 23.0, 9.5, 1.2),
            (-20.0, 13.0, 7.5, 0.9),
            (18.0, 17.0, 8.8, 1.05),
        )
    ):
        _add_cloud(collection, materials, rng, Vector((x, y, z)), scale)

    sun_data = bpy.data.lights.new("AutoToon_Sun", type="SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(2.5)
    sun_data.color = (1.0, 0.96, 0.88)
    sun = bpy.data.objects.new("AutoToon_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), 0.0, math.radians(-38.0))
    collection.objects.link(sun)

    sky = _build_sky(sun_elevation_deg=38.0, sun_rotation_deg=145.0)

    return {
        "collection": collection,
        "materials": materials,
        "ground": ground,
        "sun": sun,
        "sky": sky,
        "tree_count": len(tree_positions),
    }

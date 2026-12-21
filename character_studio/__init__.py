"""Character production system for NULL//ARC.

Runs inside Blender (``blender -b --python build_character.py``), never in the
Colab kernel, because every module depends on ``bpy``.
"""

__all__ = [
    "accessories",
    "armor",
    "assets",
    "base_body",
    "camera",
    "clothing",
    "eyes",
    "face",
    "hair",
    "materials",
    "measure",
    "mech_arm",
    "profile",
    "render_profiles",
    "studio",
]

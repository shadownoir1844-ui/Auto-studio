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
    "fit",
    "hair",
    "materials",
    "measure",
    "mech_arm",
    "mpfb_check",
    "mpfb_runtime",
    "primitives",
    "profile",
    "render_profiles",
    "studio",
]

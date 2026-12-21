"""Reusable Blender scene-building modules for AutoToon Studio.

These modules run inside Blender (``blender -b --python build_scene.py``),
never inside the Colab kernel, because they depend on ``bpy``.
"""

__all__ = ["camera", "character", "common", "render_setup", "world"]

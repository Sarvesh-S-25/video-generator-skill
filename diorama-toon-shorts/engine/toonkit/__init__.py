"""toonkit — code-only engine for 2.5D-toon-characters-in-3D-diorama shorts (Blender 5.x, EEVEE).

Modules: core (render/post), mat (materials), geo (meshes, outlines), paint/faces (drawn textures),
hats, character, env (world kits), light (presets), camera (rig), fx (cartoon effects), anim (easing).
"""
from . import anim, camera, character, core, env, faces, fx, geo, hats, light, mat, paint  # noqa: F401

__version__ = "0.1.0"

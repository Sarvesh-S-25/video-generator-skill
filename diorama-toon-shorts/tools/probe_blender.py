"""Blender API probe - run after installing or upgrading Blender, before trusting the engine.

Usage: blender -b --factory-startup -P probe_blender.py
Prints the version, render engine ids, view transforms, EEVEE/Cycles settings that exist, sky types, Grease
Pencil / Line Art availability and GPU devices. Compare with references/engine-api.md ("Blender 5.3 gotchas");
any renamed or missing item must be fixed in toonkit (core.setp() already skips missing properties).
"""
import bpy, sys

def enum(cls_or_obj, prop):
    try:
        rna = cls_or_obj.bl_rna if hasattr(cls_or_obj, "bl_rna") else cls_or_obj
        return [e.identifier for e in rna.properties[prop].enum_items]
    except Exception as ex:
        return f"ERR {ex}"

sc = bpy.context.scene
print("VERSION", bpy.app.version_string)
print("ENGINES", enum(sc.render, "engine"))
print("VIEW_TRANSFORMS", enum(sc.view_settings, "view_transform"))
print("LOOKS(sample)", enum(sc.view_settings, "look")[:12])
print("HAS eevee settings", hasattr(sc, "eevee"))
if hasattr(sc, "eevee"):
    props = [p.identifier for p in sc.eevee.bl_rna.properties]
    print("EEVEE props", [p for p in props if any(k in p for k in ("ray", "shadow", "gtao", "bloom", "volum", "motion", "sample", "fast", "horizon", "taa", "clamp", "overscan"))])
print("compositing_node_group" , hasattr(sc, "compositing_node_group"), "| node_tree", hasattr(sc, "node_tree"), "| use_nodes", hasattr(sc, "use_nodes"))
print("freestyle", hasattr(sc.render, "use_freestyle"))
print("data.grease_pencils", hasattr(bpy.data, "grease_pencils"), "| grease_pencils_v3", hasattr(bpy.data, "grease_pencils_v3"))
for t in ("GreasePencil", "GreasePencilv3", "GreasePencilLineartModifier", "LineartGpencilModifier",
          "ShaderNodeShaderToRGB", "ShaderNodeTexSky", "GeometryNodeDistributePointsOnFaces",
          "CompositorNodeGlare", "CompositorNodeLensdist", "ShaderNodeTexWave", "ShaderNodeTexGabor"):
    print("type", t, hasattr(bpy.types, t))
try:
    print("SKY types", [e.identifier for e in bpy.types.ShaderNodeTexSky.bl_rna.properties["sky_type"].enum_items])
except Exception as ex:
    print("SKY ERR", ex)
try:
    print("GLARE types", [e.identifier for e in bpy.types.CompositorNodeGlare.bl_rna.properties["glare_type"].enum_items])
except Exception as ex:
    print("GLARE ERR", ex)
# GPU devices for Cycles
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    print("CYCLES compute types", [e.identifier for e in prefs.bl_rna.properties["compute_device_type"].enum_items])
    for ct in ("ONEAPI", "CUDA", "OPTIX", "HIP", "METAL"):
        try:
            prefs.compute_device_type = ct
            prefs.get_devices()
            devs = [(d.name, d.type) for d in prefs.devices]
            print("CYCLES", ct, devs)
        except Exception as ex:
            print("CYCLES", ct, "ERR", ex)
except Exception as ex:
    print("CYCLES prefs ERR", ex)
# OpenGL / GPU backend info (EEVEE)
try:
    import gpu
    print("GPU backend", gpu.platform.backend_type_get(), "|", gpu.platform.renderer_get(), "|", gpu.platform.version_get())
except Exception as ex:
    print("GPU info ERR", ex)
# GP modifier types available on new GP objects
try:
    print("OBJECT modifier types (GP)", [e.identifier for e in bpy.types.ObjectModifiers.bl_rna.functions["new"].parameters["type"].enum_items if "GREASE" in e.identifier or "LINEART" in e.identifier][:40])
except Exception as ex:
    print("modifier enum ERR", ex)
try:
    print("ADD GP types", enum(bpy.types.OBJECT_OT_grease_pencil_add if hasattr(bpy.types, 'OBJECT_OT_grease_pencil_add') else bpy.ops.object.grease_pencil_add.get_rna_type(), "type"))
except Exception as ex:
    print("GP add enum ERR", ex)
sys.stdout.flush()

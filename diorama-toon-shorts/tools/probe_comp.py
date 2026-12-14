"""Compositor + colour-management API probe (Blender 5.x moved the compositor to node groups).

Usage: blender -b --factory-startup -P probe_comp.py
Prints which view transforms/looks can be set and the input sockets of the compositor nodes toonkit's
core.setup_post() uses (Glare, Lens Distortion, Ellipse Mask, Blur, Hue/Sat, Bright/Contrast, Mix).
"""
import bpy

sc = bpy.context.scene
vs = sc.view_settings
for vt in ("AgX", "Standard", "Filmic", "Khronos PBR Neutral"):
    try:
        vs.view_transform = vt
        looks = [e.identifier for e in vs.bl_rna.properties["look"].enum_items]
        print("VT OK", vt, "looks:", looks)
    except Exception as ex:
        print("VT FAIL", vt, ex)

tree = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
sc.compositing_node_group = tree
types = sorted(t for t in dir(bpy.types) if t.startswith("CompositorNode"))
print("COMP NODE TYPES", types)
for t in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeLensdist", "CompositorNodeMixRGB",
          "ShaderNodeMix", "CompositorNodeEllipseMask", "CompositorNodeColorBalance", "CompositorNodeHueSat",
          "CompositorNodeCurveRGB", "CompositorNodeBlur", "NodeGroupOutput", "CompositorNodeComposite",
          "CompositorNodeMapRange", "CompositorNodeAlphaOver", "CompositorNodeBokehBlur", "CompositorNodeDefocus",
          "CompositorNodeTonemap", "CompositorNodeBrightContrast", "CompositorNodeExposure", "CompositorNodeVignette"):
    try:
        n = tree.nodes.new(t)
        ins = [(s.name, s.type, getattr(s, "default_value", None) if not hasattr(getattr(s, "default_value", None), "__len__") else tuple(s.default_value)) for s in n.inputs]
        outs = [s.name for s in n.outputs]
        props = [p.identifier for p in n.bl_rna.properties if not p.is_readonly and p.identifier not in ("name", "label", "location", "width", "height", "color", "select", "show_options", "show_preview", "hide", "mute", "show_texture", "parent", "use_custom_color", "warning_propagation", "location_absolute", "width_hidden")]
        print("NODE", t, "| IN", ins, "| OUT", outs, "| PROPS", props)
    except Exception as ex:
        print("NODE FAIL", t, ex)
print("interface", hasattr(tree, "interface"))

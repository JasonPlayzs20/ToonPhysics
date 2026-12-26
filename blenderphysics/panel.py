# SPDX-License-Identifier: GPL-3.0-or-later

import bpy
# from .operators import OBJECT_OT_sample_operator


class VIEW3D_PT_sample_panel(bpy.types.Panel):
    """Creates a Panel in the 3D View Sidebar"""

    bl_label = "Physics"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Physics"    # Tab name in Sidebar

    def draw(self, context: bpy.types.Context):
        layout = self.layout
        self.layout.operator("object.build_spine")
        self.layout.operator("object.make_physics")
        self.layout.prop(context.scene, "hair_damping")
        self.layout.prop(context.scene, "stiffness")
        layout.row().label(text="RESET")
        self.layout.operator("object.reset")


        # obj = context.object
        #
        # if obj:
        #     row = layout.row()
        #     row.label(text=f"Active: {obj.name}")
        #
        #     # Button to trigger the operator
        #     row = layout.row()
        #     row.operator(OBJECT_OT_sample_operator.bl_idname, text="Run Sample Operator")
        # else:
        #     layout.label(text="Select an object")


def register():
    bpy.utils.register_class(VIEW3D_PT_sample_panel)
    bpy.types.Scene.hair_damping = bpy.props.FloatProperty(
        name="Damping", default=0.1, min=0.0, max=1.0)
    bpy.types.Scene.stiffness = bpy.props.FloatProperty(
        name="Stiffness", default=0.1, min=0.0, max=1.0
    )


def unregister():
    bpy.utils.unregister_class(VIEW3D_PT_sample_panel)
    del bpy.types.Scene.hair_damping
    del bpy.types.Scene.stiffness
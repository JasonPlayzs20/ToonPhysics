# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import dataclass
from typing import Any

import bpy
from blenderphysics.physics import Physics, Ball
from mathutils import Vector


# @dataclass
# class Ball:
#     last_pos: Vector
#     current_pos: Vector
#     length: float
#     empty: bpy.types.Object | None = None


class OBJECT_OT_build_spine(bpy.types.Operator):
    """Build spine"""
    bl_idname = "object.build_spine"
    bl_label = "Build Spine"
    bl_options = {"REGISTER", "UNDO"}

    def valid_selection(self, context: bpy.types.Context, root, selected_objects):
        children = root.children
        for obj in children:
            if obj in selected_objects:
                return obj
        return None

    def build_spine(self, context: bpy.types.Context) -> list[Any]:
        selected_objects = context.selected_objects
        active_object = context.active_object
        selected_bones = context.selected_pose_bones
        active_bone = context.active_pose_bone
        ball_list = []

        empty = bpy.data.objects.new("root." + active_bone.name, None)
        empty.location = active_object.location
        empty.empty_display_type = 'PLAIN_AXES'  # or 'ARROWS', 'CUBE', 'SPHERE', 'CIRCLE'
        empty.empty_display_size = 0.5
        bpy.context.collection.objects.link(empty)

        con = empty.constraints.new("COPY_LOCATION")
        con.target = active_object
        con.subtarget = active_bone.name

        # ball_list.append(Ball(active_object.location, active_object.location, 0, empty))

        head = active_object.matrix_world @ active_bone.head
        ball_list.append(Ball(head.copy(), head.copy(), 0, empty))
        bone = active_bone
        while bone is not None:
            tail = active_object.matrix_world @ bone.tail

            empty = bpy.data.objects.new("ball." + bone.name, None)
            empty.location = active_object.matrix_world @ bone.tail
            empty.empty_display_type = 'PLAIN_AXES'  # or 'ARROWS', 'CUBE', 'SPHERE', 'CIRCLE'
            empty.empty_display_size = 0.5
            bpy.context.collection.objects.link(empty)

            con = bone.constraints.new("DAMPED_TRACK")
            con.target = empty
            con.name = "sim"

            length = (tail - ball_list[-1].current_pos).length
            rest_offset = tail-head

            ball_list.append(Ball(tail.copy(), tail.copy(), length, empty, rest_offset))

            bone = self.valid_selection(context, bone, selected_bones)

        # while True:
        #     selection = self.valid_selection(context, selected_bonesi[0], selected_bones)
        #     if selection == None:
        #         break
        #     empty = bpy.data.objects.new("ball."+selection.name, None)
        #     empty.location = active_object.matrix_world @ selection.tail
        #     empty.empty_display_type = 'PLAIN_AXES'  # or 'ARROWS', 'CUBE', 'SPHERE', 'CIRCLE'
        #     empty.empty_display_size = 0.5
        #     bpy.context.collection.objects.link(empty)
        #
        #     con = selection.constraints.new("DAMPED_TRACK")
        #     con.target = empty
        #     ball_list.append(Ball(empty.location, empty.location,
        #                           abs(empty.location - ball_list[-1].current_pos).length, empty))
        #     selected_bonesi.pop(0)

        return ball_list
        ## now we have a chain of empties, in a list.

    def execute(self, context: bpy.types.Context) -> set[str]:
        context.scene.frame_set(context.scene.frame_start)
        self.build_spine(context)
        return {"FINISHED"}
        # con.target


class OBJECT_OT_bake_physics(bpy.types.Operator):
    """Make_Physics Operator: Builds the physics of a strand to keyframes"""
    bl_idname = "object.make_physics"
    bl_label = "Make Physics"
    bl_options = {"REGISTER", "UNDO"}

    def read_spine(self, context):
        # spine here is bone chain
        active_bone = context.active_pose_bone
        selected_bones = context.selected_pose_bones
        active_object = context.active_object

        ball_list = []
        head = active_object.matrix_world @ active_bone.head
        ball_list = [Ball(head.copy(), head.copy(), 0)]

        bone = active_bone
        while bone is not None:
            tail = active_object.matrix_world @ bone.tail
            con = bone.constraints.get("sim")

            if con is None:
                break

            length = (tail - ball_list[-1].current_pos).length
            rest_offset = tail - ball_list[-1].current_pos
            ball_list.append(Ball(tail.copy(), tail.copy(), length, con.target, rest_offset))
            bone = next((c for c in bone.children if c.constraints.get("sim")), None)

        return ball_list

    def execute(self, context: bpy.types.Context) -> set[str]:
        scene = context.scene
        arm = context.active_object
        root = context.active_pose_bone
        context.scene.frame_set(context.scene.frame_start)
        spine = self.read_spine(context)
        fps = context.scene.render.fps / context.scene.render.fps_base
        physics = Physics(fps, -9.8, spine, context.scene.hair_damping, context.scene.stiffness)
        for frame in range(context.scene.frame_start, context.scene.frame_end + 1):
            scene.frame_set(frame)
            spine[0].current_pos = (arm.matrix_world @ root.head).copy()
            physics.spine = physics.run_frame()
            for ball in spine[1:]:
                empty = ball.empty
                if empty is None:
                    continue
                ball.empty.location = ball.current_pos
                empty.keyframe_insert(data_path="location", frame=frame)

        return {"FINISHED"}


class OBJECT_OT_reset(bpy.types.Operator):
    """Reset the active object"""
    bl_idname = "object.reset"
    bl_label = "Reset"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context: bpy.types.Context) -> set[str]:
        active_bone = context.active_pose_bone

        bone = active_bone
        root_empty = bpy.data.objects.get("root." + active_bone.name)
        if root_empty:
            bpy.data.objects.remove(root_empty, do_unlink=True)
        while bone is not None:
            con = bone.constraints.get("sim")

            if con is None:
                break
            bpy.data.objects.remove(con.target, do_unlink=True)
            bone.constraints.remove(con)

            bone = next((c for c in bone.children if c.constraints.get("sim")), None)

        return {"FINISHED"}


def pose_menu_func(self, context):
    self.layout.operator(OBJECT_OT_build_spine.bl_idname)
    self.layout.operator(OBJECT_OT_bake_physics.bl_idname)
    self.layout.operator(OBJECT_OT_reset.bl_idname)


def menu_func(self, context: bpy.types.Context):
    self.layout.operator(OBJECT_OT_build_spine.bl_idname)
    self.layout.operator(OBJECT_OT_reset.bl_idname)


def register():
    bpy.utils.register_class(OBJECT_OT_build_spine)
    bpy.utils.register_class(OBJECT_OT_bake_physics)
    bpy.utils.register_class(OBJECT_OT_reset)
    bpy.types.VIEW3D_MT_object.append(menu_func)
    bpy.types.VIEW3D_MT_pose.append(pose_menu_func)


def unregister():
    bpy.utils.unregister_class(OBJECT_OT_build_spine)
    bpy.utils.unregister_class(OBJECT_OT_bake_physics)
    bpy.utils.unregister_class(OBJECT_OT_reset)
    bpy.types.VIEW3D_MT_pose.remove(pose_menu_func)
    bpy.types.VIEW3D_MT_object.remove(menu_func)


if __name__ == "__main__":
    register()

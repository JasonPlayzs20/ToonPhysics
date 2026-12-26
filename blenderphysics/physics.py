from dataclasses import dataclass

# from blenderphysics.operators import Ball
from mathutils import Vector
import bpy

'''
Define Spine as a list:
spine = list of balls, root first
ball  = [last_pos, current_pos, length]
length = distance to parent (root: 0)
'''

@dataclass
class Ball:
    last_pos: Vector
    current_pos: Vector
    length: float
    empty: bpy.types.Object | None = None
    rest_offset: Vector | None = None


class Physics:
    def __init__(self, fps, gravity, spine, hair_damping, stiffness):
        self.fps = fps
        self.gravity = gravity
        self.spine = spine
        self.hair_damping = hair_damping
        self.stiffness = stiffness

    def dt(self):
        return 1 / self.fps

    def calc_a(self):
        return Vector((0, 0, self.gravity))

    def Vi(self, index):
        return self.spine[index].current_pos - self.spine[index].last_pos

    def Vf(self, index, a):
        return self.Vi(index)*(1-self.hair_damping) + a * self.dt() * self.dt()

    def Loc_proj(self, index):
        return self.spine[index].current_pos + self.Vf(index, self.calc_a())
        # Multiply by stepping in the future

    def Loc_stiff(self,index):
        rest_pos = self.spine[index - 1].current_pos + self.spine[index].rest_offset
        proj = self.Loc_proj(index)
        gap =  rest_pos- proj
        return proj + gap*self.stiffness

    def Loc_Corr_proj(self, index):
        return self.spine[index - 1].current_pos + (
                    self.Loc_stiff(index) - self.spine[index - 1].current_pos).normalized() * self.spine[index].length

    def step(self, index):
        ball = self.spine[index]
        self.spine[index] = Ball(ball.current_pos, self.Loc_Corr_proj(index), ball.length, ball.empty, ball.rest_offset)

    def run_frame(self):
        for i in range(1, len(self.spine)):
            self.step(i)
        return self.spine

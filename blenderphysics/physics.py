class Physics:
    def __init__(self, fps, gravity):
        self.fps = fps
        self.gravity = gravity

    def dt(self):
        return 1 / self.fps


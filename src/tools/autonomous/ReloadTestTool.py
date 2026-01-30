
class ReloadTestTool_v2:
    def __init__(self):
        self.version = 2
        # print("DEBUG: ReloadTestTool V2 initialized")
    async def execute(self, **kwargs):
        return self.version

class ReloadTestTool_v2:  # noqa: N801
    def __init__(self):
        self.version = 2
        # print("DEBUG: ReloadTestTool V2 initialized")

    async def execute(self, **kwargs):
        if kwargs.get("as_dict"):
            return {
                "version": self.version,
                "request_id": str(kwargs.get("request_id", "")),
            }
        return self.version

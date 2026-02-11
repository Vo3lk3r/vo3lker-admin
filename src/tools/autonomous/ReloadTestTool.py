class ReloadTestTool_v2:  # noqa: N801
    def __init__(self):
        self.version = 2
        # print("DEBUG: ReloadTestTool V2 initialized")

    async def execute(self, **kwargs):
        as_dict = bool(kwargs.get("as_dict", False))
        request_id = kwargs.get("request_id")
        if as_dict:
            return {"version": self.version, "request_id": None if request_id is None else str(request_id)}
        return self.version

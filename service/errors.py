class ToolError(Exception):
    # Raised inside a tool to return an error envelope
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message
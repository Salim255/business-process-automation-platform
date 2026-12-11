class BusinessError(Exception):
    def __init__(self, message, status=422):
        self.message = message
        self.status = status


def require(condition, message, status=422):
    if not condition:
        raise BusinessError(message, status)

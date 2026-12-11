from app.modules.authentication.auth_shared.schemas import StrictInput


class PolicyInput(StrictInput):
    require_privileged_mfa: bool

import pyotp

from app.modules.authentication.auth_shared.contracts.primitives import IClock


class PyOtpProvider:
    def __init__(self, clock: IClock):
        self.clock = clock

    def secret(self) -> str:
        return pyotp.random_base32()

    def uri(self, secret: str, email: str) -> str:
        return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="Flowline")

    def matching_timecode(self, secret: str, code: str) -> int | None:
        if len(code) != 6 or not code.isascii() or not code.isdigit():
            return None
        otp = pyotp.TOTP(secret)
        current = int(self.clock.now().timestamp()) // otp.interval
        for offset in (-1, 0, 1):
            step = current + offset
            if pyotp.utils.strings_equal(otp.at(step * otp.interval), code):
                return step
        return None

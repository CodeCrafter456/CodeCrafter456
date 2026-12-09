import datetime as dt
import bcrypt, jwt
from .config import settings

def hash_pw(p: str) -> str: return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()
def verify_pw(p: str, h: str) -> bool: return bcrypt.checkpw(p.encode(), h.encode())

def make_token(uid: int, minutes: int = 60 * 8) -> str:
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutes)
    return jwt.encode({"sub": str(uid), "exp": exp}, settings.secret_key, "HS256")

def read_token(t: str) -> int:
    return int(jwt.decode(t, settings.secret_key, ["HS256"])["sub"])

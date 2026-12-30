"""パスワードの保存と照合（第3回）。
- 既定（弱い版）：塩なしの SHA-256。同じパスワードは必ず同じ値になり、計算も一瞬
- 直した版（FIXES=pwhash）：Argon2id。塩は自動で付き、わざと遅く・メモリを使う
  設定値は OWASP Password Storage Cheat Sheet の最小構成（メモリ 19 MiB・反復 2・並列 1）
"""
import hashlib
import hmac

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

_ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
_DUMMY = _ph.hash("dummy-not-a-real-password")


def sha(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def make(pw, slow):
    return _ph.hash(pw) if slow else sha(pw)


def is_legacy(stored):
    return not stored.startswith("$argon2")


def verify(stored, pw, slow=False):
    """stored が None（ユーザーがいない）のときも、直した版では同じくらい時間をかける"""
    if stored is None:
        if slow:
            try:
                _ph.verify(_DUMMY, pw)
            except VerificationError:
                pass
        return False
    if is_legacy(stored):
        return hmac.compare_digest(stored, sha(pw))
    try:
        return _ph.verify(stored, pw)
    except VerificationError:
        return False

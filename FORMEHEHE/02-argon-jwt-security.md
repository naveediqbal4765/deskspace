# 02 — Argon2 & JWT Security (Line-by-Line)

Files covered:
- `backend/src/deskspace_backend/core/security.py`
- `backend/src/deskspace_backend/dependencies.py`

---

## 1. Password Hashing with Argon2 (`core/security.py`)

```python
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

_password_hasher = PasswordHash((Argon2Hasher(),))
```
- **`PasswordHash((Argon2Hasher(),))`**: Creates a password hasher using **Argon2id** (the modern standard for password hashing). We never store plaintext passwords in PostgreSQL.

```python
def hash_password(plain_password: str) -> str:
    return _password_hasher.hash(plain_password)
```
- Called during `POST /auth/register`. Turns `"test1234"` into an irreversible salted Argon2 hash stored in `users.password_hash`.

```python
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _password_hasher.verify(plain_password, hashed_password)
```
- Called during `POST /auth/login`. Safely compares the typed password against the stored hash.

---

## 2. JWT Tokens with PyJWT (`core/security.py`)

```python
def create_access_token(
    subject: uuid.UUID,
    expires_delta: timedelta | None = None,
) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    now = datetime.now(timezone.utc)
    expire = now + expires_delta

    payload: dict[str, Any] = {
        "sub": str(subject),
        "exp": expire,
        "iat": now,
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
```
- **`"sub"`**: Subject — the user's UUID.
- **`"exp"`**: Expiration timestamp (default 15 minutes from `settings.access_token_expire_minutes`).
- **`"iat"`**: Issued-at timestamp.
- **`jwt.encode(...)`**: Signs the payload with `settings.jwt_secret_key` using `HS256`. Anyone can read the payload, but **nobody can forge it** without the secret key.

```python
def decode_access_token(token: str) -> dict[str, Any]:
```
- Verifies the signature and expiration. Raises `ExpiredSignatureError` or `InvalidTokenError` if tampered with or expired.

---

## 3. Route Guards (`dependencies.py`)

```python
bearer_scheme = HTTPBearer()
SessionDep = Annotated[Session, Depends(get_session)]
```
- **`HTTPBearer()`**: Tells FastAPI to look for `Authorization: Bearer <token>` in incoming request headers.

```python
def get_current_user(
    session: SessionDep,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
```
1. Extracts `token = credentials.credentials`.
2. Calls `get_token_subject(token)` to decode the UUID.
3. Queries PostgreSQL: `select(User).where(User.id == user_id)`.
4. If missing or `not user.is_active`, raises `HTTP 401 Unauthorized`.

```python
def get_current_customer(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != UserRole.customer:
        raise HTTPException(status_code=403, detail="Customer access required.")
    return user

def get_current_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user
```
- Every `/customer/*` route depends on `get_current_customer`.
- Every `/admin/*` route depends on `get_current_admin`.
- A customer token calling `/admin/products` automatically gets **403 Forbidden**.

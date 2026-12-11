from datetime import datetime, timedelta, timezone
import os

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from database import get_db
from models import Area, User
from schemas import LoginRequest, TokenOut, UserCreate, UserOut

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "cambia-este-secreto-jwt-desarrollo")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))
PUBLIC_ROLES = {"secretaria", "comite", "honor"}

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)

router = APIRouter()


def crear_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Firma un token JWT con expiración."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _resolve_user_from_token(token: str, db: Session) -> User | None:
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        username: str | None = payload.get("sub")
        if not username:
            return None
    except JWTError:
        return None

    return db.query(User).filter(User.username == username, User.activo.is_(True)).first()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Valida el JWT del encabezado Authorization y retorna el usuario activo."""
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciales inválidas o token expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or not credentials.credentials:
        raise cred_exc

    user = _resolve_user_from_token(credentials.credentials, db)
    if user is None:
        raise cred_exc
    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Retorna el usuario activo si se envió un JWT válido, o None para consultas públicas."""
    if credentials is None or not credentials.credentials:
        return None
    return _resolve_user_from_token(credentials.credentials, db)


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Autentica usuario y contraseña con bcrypt y devuelve el JWT."""
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not user.activo or not pwd_context.verify(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )

    token = crear_access_token(
        {
            "sub": user.username,
            "role": user.role,
            "area_id": user.area_id,
        }
    )
    return TokenOut(
        access_token=token,
        role=user.role,
        area_id=user.area_id,
    )


@router.post("/registro", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def registro(
    payload: UserCreate,
    db: Session = Depends(get_db),
):
    """Registro público de usuarios (el rol admin no está permitido en el registro)."""
    if payload.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El rol admin no está disponible para registro público",
        )

    if payload.role not in PUBLIC_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Rol inválido. Permitidos: {', '.join(sorted(PUBLIC_ROLES))}",
        )

    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre de usuario ya existe",
        )

    if payload.area_id is not None:
        area = db.query(Area).filter(Area.id == payload.area_id).first()
        if not area:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Área {payload.area_id} no encontrada",
            )

    nuevo_usuario = User(
        username=payload.username,
        password_hash=pwd_context.hash(payload.password),
        role=payload.role,
        area_id=payload.area_id,
        activo=True,
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario

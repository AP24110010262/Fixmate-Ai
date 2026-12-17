from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, get_token_jti
from app.core.security import create_access_token, hash_password, verify_password
from app.database import get_db
from app.memory.hindsight_service import build_bank_id, hindsight_service
from app.models.models import RevokedToken, User
from app.schemas.schemas import AuthResponse, LoginRequest, RegisterRequest, UserOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(
        (User.username == payload.username) | (User.email == payload.email.lower())
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered.",
        )

    user = User(
        username=payload.username.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        hindsight_bank_id="pending",
    )
    db.add(user)
    db.flush()  # Assign user.id before building deterministic isolated bank_id
    user.hindsight_bank_id = build_bank_id(user.id)
    db.commit()
    db.refresh(user)

    bank_res = await hindsight_service.ensure_user_bank(user.hindsight_bank_id, user.username)
    token, _, _ = create_access_token(user.id, user.username)

    return AuthResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        hindsight_bank_status=bank_res.get("status", "unknown"),
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.username_or_email.strip()
    user = db.query(User).filter(
        (User.username == ident) | (User.email == ident.lower())
    ).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    bank_res = await hindsight_service.ensure_user_bank(user.hindsight_bank_id, user.username)
    token, _, _ = create_access_token(user.id, user.username)

    return AuthResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        hindsight_bank_status=bank_res.get("status", "unknown"),
    )


@router.post("/logout")
def logout(
    jti: str | None = Depends(get_token_jti),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if jti:
        exists = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
        if not exists:
            db.add(RevokedToken(jti=jti))
            db.commit()
    return {"status": "ok", "message": f"User {current_user.username} logged out."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.delete("/delete-data")
async def delete_my_data(
    delete_account: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """User-controlled deletion of Hindsight memory bank and SQLite troubleshooting records."""
    bank_res = await hindsight_service.delete_user_bank(current_user.hindsight_bank_id)

    if delete_account:
        db.delete(current_user)
        db.commit()
        return {"status": "ok", "deleted": "account_and_all_data", "hindsight": bank_res}

    # Keep account but wipe incidents, conversations, devices, and re-init fresh Hindsight bank
    for inc in list(current_user.incidents):
        db.delete(inc)
    for conv in list(current_user.conversations):
        db.delete(conv)
    for dev in list(current_user.devices):
        db.delete(dev)
    db.commit()
    reinit_res = await hindsight_service.ensure_user_bank(current_user.hindsight_bank_id, current_user.username)
    return {
        "status": "ok",
        "deleted": "troubleshooting_history_and_memories",
        "hindsight_delete": bank_res,
        "hindsight_reinit": reinit_res,
    }

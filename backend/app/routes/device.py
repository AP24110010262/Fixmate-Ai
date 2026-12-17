from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.database import get_db
from app.diagnostics.engine import detect_environment
from app.models.models import Device, User
from app.schemas.schemas import DeviceDetectRequest, DeviceDetectResponse, DeviceOut

router = APIRouter(prefix="/api/device", tags=["Device"])


@router.get("/profile", response_model=DeviceOut | None)
def get_device_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    device = db.query(Device).filter(Device.user_id == current_user.id).order_by(Device.last_detected.desc()).first()
    if not device:
        detected = detect_environment()
        device = Device(
            user_id=current_user.id,
            device_name=detected["device_name"],
            operating_system=detected["operating_system"],
            os_version=detected["os_version"],
            environment=detected["environment"],
        )
        db.add(device)
        db.commit()
        db.refresh(device)
    return DeviceOut.model_validate(device)


@router.post("/detect", response_model=DeviceDetectResponse)
def detect_device(
    payload: DeviceDetectRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    preferred = payload.preferred_environment if payload else None
    detected = detect_environment(preferred_environment=preferred)

    device = db.query(Device).filter(Device.user_id == current_user.id).order_by(Device.last_detected.desc()).first()
    if device:
        device.device_name = detected["device_name"]
        device.operating_system = detected["operating_system"]
        device.os_version = detected["os_version"]
        device.environment = detected["environment"]
        device.last_detected = datetime.now(timezone.utc)
    else:
        device = Device(
            user_id=current_user.id,
            device_name=detected["device_name"],
            operating_system=detected["operating_system"],
            os_version=detected["os_version"],
            environment=detected["environment"],
        )
        db.add(device)
    db.commit()
    db.refresh(device)

    msg = (
        "Both Windows 11 and Ubuntu (WSL) were detected. Please confirm which environment you are troubleshooting."
        if detected["ambiguous"]
        else f"Environment confirmed as {detected['operating_system']} ({detected['environment']})."
    )

    return DeviceDetectResponse(
        device=DeviceOut.model_validate(device),
        ambiguous=detected["ambiguous"],
        wsl_available=detected["wsl_available"],
        wsl_distros=detected["wsl_distros"],
        message=msg,
    )

from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username_or_email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    hindsight_bank_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    hindsight_bank_status: str = "ready"


# ---------- Device ----------
class DeviceOut(BaseModel):
    id: int
    user_id: int
    device_name: str
    operating_system: str
    os_version: str
    environment: str
    last_detected: datetime

    model_config = {"from_attributes": True}


class DeviceDetectRequest(BaseModel):
    preferred_environment: Optional[Literal["windows_11", "wsl_ubuntu", "linux", "macos"]] = None
    confirm_ambiguous: bool = False


class DeviceDetectResponse(BaseModel):
    device: DeviceOut
    ambiguous: bool = False
    wsl_available: bool = False
    wsl_distros: list[str] = Field(default_factory=list)
    message: str


# ---------- Diagnostics ----------
class DiagnosticRunRequest(BaseModel):
    action_id: str = Field(..., min_length=2, max_length=100)
    environment: Optional[Literal["windows_11", "wsl_ubuntu"]] = None
    incident_id: Optional[int] = None
    target_arg: Optional[str] = Field(default=None, max_length=128)


class DiagnosticAttemptOut(BaseModel):
    id: int
    incident_id: int
    diagnostic_action: str
    command_description: str
    output_summary: Optional[str] = None
    attempt_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------- Diagnosis & Chat ----------
class ProposedCommand(BaseModel):
    action_id: Optional[str] = None
    command: str
    environment: str
    what_it_does: str
    why_recommended: str
    possible_risks: str
    requires_approval: bool = True
    is_destructive_blocked: bool = False
    is_read_only: bool = False


class DiagnosisStartRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=255)
    problem_description: str = Field(..., min_length=5, max_length=8000)
    error_message: Optional[str] = Field(default=None, max_length=8000)
    terminal_output: Optional[str] = Field(default=None, max_length=16000)
    environment: Optional[Literal["windows_11", "wsl_ubuntu"]] = None
    run_auto_readonly_diagnostics: bool = True


class DiagnosisFollowUpRequest(BaseModel):
    incident_id: int
    message: str = Field(..., min_length=1, max_length=8000)
    error_message: Optional[str] = Field(default=None, max_length=8000)
    terminal_output: Optional[str] = Field(default=None, max_length=16000)
    environment: Optional[Literal["windows_11", "wsl_ubuntu"]] = None


class ChatMessageRequest(BaseModel):
    incident_id: Optional[int] = None
    session_id: Optional[str] = None
    content: str = Field(..., min_length=1, max_length=8000)
    error_message: Optional[str] = Field(default=None, max_length=8000)
    terminal_output: Optional[str] = Field(default=None, max_length=16000)
    environment: Optional[Literal["windows_11", "wsl_ubuntu"]] = None


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    sender: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentOut(BaseModel):
    id: int
    user_id: int
    device_id: Optional[int] = None
    title: str
    description: str
    category: str
    error_message: Optional[str] = None
    root_cause: Optional[str] = None
    root_cause_confidence: Optional[float] = None
    status: str
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class IncidentDetailOut(BaseModel):
    incident: IncidentOut
    attempts: list[DiagnosticAttemptOut] = Field(default_factory=list)
    messages: list[MessageOut] = Field(default_factory=list)
    session_id: Optional[str] = None


# ---------- Solutions ----------
class SolutionApproveRequest(BaseModel):
    incident_id: int
    attempt_id: Optional[int] = None
    command: str = Field(..., min_length=1, max_length=500)
    command_description: str = Field(..., min_length=2, max_length=500)
    environment: Literal["windows_11", "wsl_ubuntu"] = "windows_11"
    execute_if_allowlisted: bool = False


class SolutionRejectRequest(BaseModel):
    incident_id: int
    attempt_id: Optional[int] = None
    command: str = Field(..., min_length=1, max_length=500)
    reason: Optional[str] = Field(default="User rejected proposed command.", max_length=1000)


class SolutionVerifyRequest(BaseModel):
    incident_id: int
    attempt_id: Optional[int] = None
    solution_summary: str = Field(..., min_length=2, max_length=2000)
    worked: bool
    app_opens_now: Optional[bool] = None
    original_error_still_appearing: Optional[bool] = None
    system_behaving_normally: Optional[bool] = None
    verification_evidence: Optional[str] = Field(default=None, max_length=4000)
    verification_level: Literal[
        "user_confirmed_success",
        "independently_verified",
        "unverified_success",
        "failed",
    ] = "user_confirmed_success"


# ---------- Memory (Hindsight) ----------
class MemoryRetainRequest(BaseModel):
    content: str = Field(..., min_length=5, max_length=12000)
    context: Optional[str] = Field(default="fixmate_manual_retain", max_length=255)
    incident_id: Optional[int] = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)


class MemoryRecallRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    budget: Literal["low", "mid", "high"] = "mid"
    tags: Optional[list[str]] = None
    max_tokens: int = Field(default=2048, ge=128, le=8192)


class MemoryReflectRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    budget: Literal["low", "mid", "high"] = "low"
    context: Optional[str] = Field(default=None, max_length=1000)
    include_facts: bool = True


class MemoryOperationStatus(BaseModel):
    operation: str
    status: str  # ok | unavailable | unconfigured | error
    bank_id: str
    detail: Optional[str] = None
    data: Any = None

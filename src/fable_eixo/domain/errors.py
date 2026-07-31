"""Erros estruturados do runtime."""

from __future__ import annotations


class FableError(Exception):
    code = "FABLE_ERROR"

    def __init__(self, message: str, **details: object) -> None:
        super().__init__(message)
        self.message = message
        self.details = details

    def to_dict(self) -> dict:
        return {"code": self.code, "message": self.message,
                "details": self.details}


class NotImplementedModule(FableError):
    """Módulo registrado porém desativado nesta fase."""
    code = "NOT_IMPLEMENTED"


class FeatureDisabled(FableError):
    """Interface futura desativada (ex.: APOL_CLOUD_BROWSER)."""
    code = "FEATURE_DISABLED"


class BlockedCaptchaOr2FA(FableError):
    code = "BLOCKED_CAPTCHA_OR_2FA"


class BlockedApolInteractiveAuth(FableError):
    code = "BLOCKED_APOL_INTERACTIVE_AUTH"


class BlockedMissingData(FableError):
    code = "BLOCKED_MISSING_DATA"


class BlockedSourceConflict(FableError):
    code = "BLOCKED_SOURCE_CONFLICT"


class BlockedLetterhead(FableError):
    code = "BLOCKED_MISSING_OR_INVALID_LETTERHEAD"


class BlockedPdfRuntime(FableError):
    code = "BLOCKED_PDF_RUNTIME"


class UnauthorizedError(FableError):
    code = "UNAUTHORIZED"


class ForbiddenError(FableError):
    code = "FORBIDDEN"


class SignatureProhibited(FableError):
    """Tentativa de assinatura/protocolo automático — sempre rejeitada."""
    code = "SIGNATURE_OR_FILING_PROHIBITED"

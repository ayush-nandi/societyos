from typing import NoReturn

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError


def raise_integrity_conflict(error: IntegrityError) -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="The requested change conflicts with existing records.",
    ) from error

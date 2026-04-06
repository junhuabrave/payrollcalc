from decimal import Decimal

from pydantic import BaseModel


class UploadRowPreview(BaseModel):
    row_number: int
    employee_code: str
    employee_id: int | None
    employee_name: str | None
    hours_worked: Decimal | None
    shop_revenue: Decimal | None
    errors: list[str]
    warnings: list[str]


class UploadPreviewResponse(BaseModel):
    total_rows: int
    valid_rows: int
    error_rows: int
    rows: list[UploadRowPreview]


class UploadCommitRequest(BaseModel):
    rows: list[UploadRowPreview]

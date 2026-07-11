from typing import Literal

from app.schemas.common import BaseSchema


class FeedbackRequest(BaseSchema):
    feedback: Literal["up", "down"]

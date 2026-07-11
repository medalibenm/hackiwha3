from pydantic import ConfigDict

from app.schemas.common import BaseSchema


class Stats(BaseSchema):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    total_events: int
    total_opportunities: int
    active_brands: int

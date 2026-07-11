from enum import Enum


class BrandStatusEnum(str, Enum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CHURNED = "CHURNED"


class EventStatusEnum(str, Enum):
    RAW = "RAW"
    VERIFIED = "VERIFIED"
    ARCHIVED = "ARCHIVED"


class TrendStageEnum(str, Enum):
    RISING = "RISING"
    PEAKING = "PEAKING"
    FADING = "FADING"


class SentimentEnum(str, Enum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    NEUTRAL = "NEUTRAL"
    MIXED = "MIXED"


class OpportunityStatusEnum(str, Enum):
    PENDING = "PENDING"
    VIEWED = "VIEWED"
    DISMISSED = "DISMISSED"
    ACTED_ON = "ACTED_ON"


class RiskLevelEnum(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class BrandUserRoleEnum(str, Enum):
    OWNER = "OWNER"
    MEMBER = "MEMBER"


class APIProviderEnum(str, Enum):
    CURRENTSAPI = "CURRENTSAPI"
    GROQ = "GROQ"
    MISTRAL = "MISTRAL"

export type BrandStatus = "ACTIVE" | "PAUSED" | "CHURNED";
export type OpportunityStatus = "PENDING" | "VIEWED" | "DISMISSED" | "ACTED_ON";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";
export type Sentiment = "POSITIVE" | "NEGATIVE" | "NEUTRAL" | "MIXED";
export type TrendStage = "RISING" | "PEAKING" | "FADING";
export type EventStatus = "RAW" | "VERIFIED" | "ARCHIVED";

export interface TokenOut {
  access_token: string;
  token_type: string;
}

export interface BrandCreate {
  name: string;
  brand_identity: string;
  brand_values: string;
  target_audience: string;
  industry: string;
  brand_voice: string;
}

export interface BrandOut extends BrandCreate {
  id: string;
  status: BrandStatus;
  created_at: string;
  updated_at: string;
}

export interface EventOut {
  id: string;
  title: string;
  summary: string;
  sentiment: Sentiment | null;
  trend_stage: TrendStage | null;
  theme: string;
  ethical_alignment: string;
  target_audience: string;
  industry: string;
  brand_voice: string;
  status: EventStatus;
  source_count: number;
  detected_at: string;
  verified_at: string | null;
}

export interface OpportunityOut {
  id: string;
  event_id: string;
  brand_id: string;
  similarity_theme: number;
  similarity_ethical: number;
  similarity_audience: number;
  similarity_industry: number;
  similarity_voice: number;
  composite_score: number;
  relevance_score: number;
  confidence_score: number;
  match_reasoning: Record<string, string>;
  status: OpportunityStatus;
  created_at: string;
  event: EventOut | null;
}

export interface RiskAssessmentOut {
  id: string;
  opportunity_id: string;
  risk_level: RiskLevel;
  risk_factors: string[] | null;
  recommendation: string;
  created_at: string;
}

export interface CampaignRecommendationOut {
  id: string;
  opportunity_id: string;
  concepts: string[] | null;
  content_ideas: string[] | null;
  ad_angles: string[] | null;
  cta: string | null;
  created_at: string;
}

export interface OpportunityDetailOut extends OpportunityOut {
  risk_assessment: RiskAssessmentOut | null;
  campaign_recommendation: CampaignRecommendationOut | null;
}

export interface OpportunityListOut {
  items: OpportunityOut[];
  total: number;
  skip: number;
  limit: number;
}

export interface Stats {
  total_events: number;
  total_opportunities: number;
  active_brands: number;
}

export interface CostReport {
  window_days: number;
  by_provider: Record<string, { calls: number; tokens_in: number; tokens_out: number; cost_estimate: number }>;
  fallback_rate_percent: number;
}

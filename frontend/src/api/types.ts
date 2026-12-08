// Types of the API responses — a copy of the Pydantic models in src/app/api.py.
// Kept in sync by tests/test_frontend_types.py: if a field is added or removed on one side, that test fails.

export interface AlsoOn {
  id: string
  source: string
  source_name: string
  url: string
}

export interface OfferCard {
  id: string
  source: string
  source_name: string
  url: string
  title: string
  company: string | null
  location: string | null
  governorate: string | null
  contract_type: string | null
  work_mode: string | null
  experience: string | null
  education_level: string | null
  salary: string | null
  date_posted: string | null
  date_expires: string | null
  predicted_domain: string | null
  domain_name: string | null
  confidence: number | null
  secondary_domain: string | null
  secondary_domain_name: string | null
  secondary_confidence: number | null
  also_on: AlsoOn[]
}

export interface OfferDetail extends OfferCard {
  description: string | null
}

export interface OfferPage {
  total: number
  page: number
  page_size: number
  pages: number
  items: OfferCard[]
}

export interface Option {
  value: string
  label: string | null
  count: number
}

export interface FilterOptions {
  domains: Option[]
  governorates: Option[]
  contracts: Option[]
  sources: Option[]
  experiences: Option[]
  education_levels: Option[]
  work_modes: Option[]
  salary_shown: number
  sorts: string[]
}

export interface Meta {
  visible_offers: number
  last_update: string | null
  model_version: string | null
  today: string
}

export interface DayCount {
  date: string
  count: number
}

export interface Stats extends Meta {
  by_domain: Option[]
  by_source: Option[]
  by_governorate: Option[]
  by_contract: Option[]
  per_day: DayCount[]
  with_secondary_domain: number
  average_confidence: number | null
  collected_total: number
  collected_since: string | null
  collected_new: number
  duplicates_found: number
}

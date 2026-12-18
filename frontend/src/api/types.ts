export type Band = "FORTE" | "MEDIA" | "FRACA";
export type Eligibility = "ELEGIVEL" | "INELEGIVEL" | "VERIFICAR" | null;
export type SkillLevel = "producao" | "projeto" | "estudado";
export type LangLevel = "basico" | "intermediario" | "avancado" | "fluente" | "nativo";
export type Seniority = "junior" | "pleno" | "senior" | "staff" | "principal";

export const STATUSES = [
  "NOVA", "VERIFICAR", "INELEGIVEL", "CANDIDATEI", "ENTREVISTA", "RECUSADO", "OFERTA", "DESCARTEI",
] as const;
export type JobStatus = (typeof STATUSES)[number];

export interface JobSummary {
  id: number;
  title: string;
  company: string;
  source: string;
  attribution: string | null;
  url: string;
  location: string;
  posted_at: string | null;
  collected_at: string;
  manual: boolean;
  score: number | null;
  band: Band | null;
  status: JobStatus;
  status_updated_at: string | null;
  eligibility: Eligibility;
  eligibility_reason: string | null;
  extraction_status: "PENDENTE" | "OK" | "ERRO_EXTRACAO" | "NAO_NECESSARIA";
  recommendation: string | null;
  top_gaps: string[];
  seniority: string | null;
}

export interface Component {
  label: string;
  value: number;
  weight: number;
  points: number;
  max_points: number;
  detail: string;
}

export interface Gap {
  text: string;
  impact: number;
  kind: string;
  highlight?: boolean;
}

export interface ScoreDetail {
  score: number;
  raw_score: number;
  band: Band;
  components: Record<string, Component>;
  penalties: { reason: string; factor: number }[];
  top_gaps: Gap[];
  all_gaps: Gap[];
  matches: { requirement: string; skill: string; level: SkillLevel; kind: string }[];
}

export interface JobDetail extends JobSummary {
  description: string;
  eligibility_snippet: string | null;
  eligibility_source: string | null;
  extraction: Record<string, any> | null;
  extraction_error: string | null;
  score_detail: ScoreDetail | null;
  tokens_in: number;
  tokens_out: number;
  llm_model: string | null;
  history: { from: string | null; to: string; at: string; by: string }[];
}

export interface ProfileSkill {
  name: string;
  level: SkillLevel;
}
export interface Profile {
  name: string | null;
  current_title: string | null;
  seniority: Seniority;
  years_experience: number;
  skills: ProfileSkill[];
  business_domains: string[];
  languages: { language: string; level: LangLevel }[];
  english_level: LangLevel;
  location: string | null;
}

export interface ResumeInfo {
  lang: "pt" | "en";
  filename: string;
  uploaded_at: string;
  chars: number;
  text_method: string;
  preview: string;
}

export interface ProfileState {
  profile: Profile | null;
  updated_at: string | null;
  resumes: { pt: ResumeInfo | null; en: ResumeInfo | null };
  last_extraction: { profile: Profile; divergences: Divergence[] } | null;
  last_extraction_at: string | null;
}

export interface Divergence {
  field: string;
  pt_value: string;
  en_value: string;
}

export interface DiffItem {
  id: string;
  kind: string;
  field?: string;
  label: string;
  saved: any;
  new: any;
}

export interface ExtractResult {
  extracted: Profile;
  divergences: Divergence[];
  diff: DiffItem[];
  has_saved: boolean;
}

export interface Company {
  id: number;
  name: string;
  platform: "greenhouse" | "lever" | "ashby";
  slug: string;
  notes: string;
  active: boolean;
  last_test_count: number | null;
  last_test_error: string | null;
  last_test_at: string | null;
}

export interface BoardTest {
  ok: boolean;
  count: number;
  sample: string[];
  error: string | null;
}

export interface CollectionRun {
  id: number;
  trigger: string;
  status: "RODANDO" | "CONCLUIDA" | "ERRO";
  started_at: string;
  finished_at: string | null;
  sources: Record<string, { fetched: number; matched: number; new: number; error: string | null }>;
  new_jobs: number;
  evaluated: number;
  extraction_errors: number;
  pending_left: number;
  tokens_in: number;
  tokens_out: number;
  message: string | null;
}

export interface Settings {
  weights: Record<"obrigatorias" | "desejaveis" | "senioridade" | "dominio" | "idioma" | "anos", number>;
  skill_level_values: Record<SkillLevel, number>;
  bands: { forte: number; media: number };
  penalties: { senioridade_staff: number; idioma_fluente: number };
  synonyms: Record<string, string[]>;
  keywords: string[];
  schedule: { enabled: boolean; times: string[] };
  max_llm_per_run: number;
}

export interface CalibrationStatus {
  applications: number;
  with_known_outcome: number;
  positives: number;
  min_required: number;
  missing: number;
  ready_to_train: boolean;
  model_trained: boolean;
  trained_at: string | null;
  definition: string;
}

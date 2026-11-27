// SAFER - Secure AI-Enabled Forensic Evidence Repository
// Type definitions

export interface User {
  id: string;
  username: string;
  email: string;
  role: 'admin' | 'lead_investigator' | 'investigator' | 'auditor';
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
  user: User;
}

export type LoginResponse = AuthTokens;

export interface UserCreate {
  username: string;
  email: string;
  password: string;
  role?: string;
}

export interface Case {
  case_id: string;
  case_name: string;
  category: string;
  description?: string;
  status: 'open' | 'active' | 'closed' | 'archived';
  created_by: string;
  created_at: string;
  updated_at?: string;
  assigned_investigators?: AssignedInvestigator[];
}

export interface AssignedInvestigator {
  user_id: string;
  username: string;
  email?: string;
  role: string;
  permissions: string[];
  assigned_at: string;
}

export interface Evidence {
  evidence_id: string;
  case_id: string;
  filename: string;
  file_type: string;
  file_size: number;
  sha256_hash: string;
  status: string;
  source?: string;
  category?: string;
  ai_classification?: AIClassification;
  integrity_status?: string;
  acquired_at: string;
  uploaded_by: string;
}

export interface AIClassification {
  category: string;
  confidence: number;
  subcategories?: string[];
}

export interface CustodyEvent {
  event_id: string;
  evidence_id: string;
  case_id: string;
  actor: string;
  action: string;
  details?: string;
  timestamp: string;
}

export interface LedgerTransaction {
  block_number: number;
  transaction_id: string;
  evidence_id?: string;
  evidence_id_str?: string;
  case_id?: string;
  case_id_str?: string;
  operation: string;
  evidence_hash?: string;
  actor?: string;
  actor_id_str?: string;
  timestamp: string;
  hash?: string;
  previous_hash?: string;
  previous_block_hash?: string;
  current_block_hash: string;
}

export interface LedgerVerification {
  is_valid: boolean;
  total_blocks: number;
  verified_blocks: number;
  errors: string[];
  verification_time_ms: number;
  valid?: boolean;
  blocks_verified?: number;
}

export interface AuditLog {
  id: number;
  event_id: string;
  actor_id: number | null;
  actor?: string;
  activity: string;
  details: string;
  ip_address: string;
  timestamp: string;
}

export type AuditLogEntry = AuditLog;

export interface DashboardData {
  total_cases: number;
  total_evidence: number;
  encrypted_objects: number;
  ai_classified: number;
  integrity_passed: number;
  integrity_alerts: number;
  recent_custody_events: CustodyEvent[];
  case_status_distribution: { status: string; count: number }[];
}

export interface SearchResult {
  evidence_id: string;
  case_id: string;
  filename: string;
  category?: string | null;
  similarity_score: number;
  acquisition_time: string;
  integrity_verified: boolean;
  acquired_at?: string;
  integrity_status?: string;
  snippet?: string;
}

export interface SemanticSearchResponse {
  query: string;
  results: SearchResult[];
  total_results: number;
  search_time_ms: number;
}

export interface CaseReport {
  case: Case;
  evidence_list: any[];
  ai_results: any[];
  custody_chain: any[];
  ledger_transactions: any[];
  integrity_summary: Record<string, any>;
  generated_at: string;
}

export interface Report {
  case_summary: Case;
  evidence_inventory: Evidence[];
  ai_analysis: AIClassification[];
  custody_chain: CustodyEvent[];
  ledger_transactions: LedgerTransaction[];
  integrity_summary: {
    total_checks: number;
    passed: number;
    failed: number;
    pending: number;
  };
  generated_at: string;
}

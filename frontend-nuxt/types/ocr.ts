export interface PassportFields {
  full_name: string
  birth_date: string
  passport_series: string
  passport_number: string
  issue_date: string
  issued_by: string
  department_code: string
  registration_address: string
  gender?: string | null
}

export interface OCRMetadata {
  engine: string
  confidence: number
  processing_ms: number
}

export interface OCRResult {
  fields: PassportFields
  metadata: OCRMetadata
  raw_text: string
}

export interface OCRResponse {
  result_id: string
  data: OCRResult
}


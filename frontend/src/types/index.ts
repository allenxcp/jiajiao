export interface User {
  id: string
  username: string
  phone: string
  email?: string
  avatar?: string
  role: 'student' | 'teacher' | 'admin'
  status?: string
}

export interface Notification {
  id: string
  title: string
  content: string
  is_read: boolean
  created_at: string
}

export interface Stats {
  appointments?: number
  orders?: number
  demands?: number
  favorites?: number
  [key: string]: number | undefined
}

export interface Course {
  id: string
  subject?: string
  title?: string
  status?: string
  student_name?: string
  schedule?: string
  created_at?: string
}

export interface Order {
  id: string
  title?: string
  status?: string
  detail?: string
  created_at?: string
}

export interface Demand {
  id: string
  title: string
  subject: string
  grade_level: string
  description: string
  budget_min: number | null
  budget_max: number | null
  work_type: string
  gender: string
  is_urgent: boolean
  preferred_time: string[]
  status?: string
  created_at?: string
}

export interface Teacher {
  id: string
  username: string
  avatar?: string
  subjects: string[]
  grade_levels: string[]
  price_min: number
  price_max: number
  teaching_years?: string
  teach_type: string
  available_times: string[]
  introduction?: string
  audit_status: string
}

export interface Appointment {
  id: string
  status: string
  subject?: string
  student_name?: string
  schedule?: string
}

export interface Pagination<T> {
  count: number
  results: T[]
  next?: string
  previous?: string
}
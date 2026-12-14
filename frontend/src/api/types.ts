export type Role = 'coach' | 'student'
export type Kind = 'private' | 'group'
export type BookingStatus = 'booked' | 'completed' | 'cancelled' | 'no_show_charged' | 'no_show_waived'
export interface User { id: number; username: string; display_name: string; role: Role }
export interface SessionState { user: User | null; brand: { display_name: string; coach_name: string }; csrf_token: string; features: { corrections_enabled: boolean } }
export interface Student { id: number; name: string; registered: boolean }
export interface Wallet { kind: Kind; label: string; remaining: number; reserved: number; available: number; expired: number; expiring: { expires_on: string; units: number }[] }
export interface Page<T> { items: T[]; pagination: { page: number; page_size: number; total: number } }
export interface Exercise { name: string; sets: number | null; reps: number | null; weight: string | null; duration: number | null }
export type MuscleGroup = 'chest' | 'back' | 'shoulders' | 'arms' | 'core' | 'glutes' | 'legs'
export interface TrainingSummary {
  week_start: string
  week_end: string
  in_progress: boolean
  lesson_count: number
  training_days: number
  lessons_with_exercises: number
  unmapped_exercises: number
  muscle_days: { [group in MuscleGroup]: number }
}
export interface Course { id: number; title: string; kind: Kind; start: string; end: string; location: string; capacity: number; occupied: number; slots_left: number; cancelled: boolean; my_booking_id: number | null; my_waitlist_id: number | null }
export interface Booking { id: number; status: BookingStatus; session: Course; student?: Student; record?: Record | null; can_cancel: boolean; can_finish: boolean; correction_revision: number; corrections: CorrectionEvent[] }
export interface Lesson { source: 'direct' | 'booking'; id: number; student: Student; title: string | null; kind: Kind; occurred_on: string; exercises: Exercise[]; note: string; status: 'active' | 'voided'; corrections: CorrectionEvent[] }
export interface LessonResult { lesson: Lesson; wallets: Wallet[] }
export interface Credit { id: number; source: 'entry' | 'correction'; kind: Kind; entry_type: 'purchase' | 'consume' | 'correction'; units: number; delta: number; effective_units: number | null; correction_revision: number | null; corrections: CorrectionEvent[]; booking_id: number | null; direct_lesson_id: number | null; created_at: string; title: string; expires_on: string | null }
export interface CorrectionEvent { id: number; action: 'purchase_units' | 'direct_void' | 'booking_outcome'; delta: number; balance_change: number; before_units: number | null; after_units: number | null; before_status: string; after_status: string; reason: string; created_at: string; actor_name: string }
export interface CorrectionResult { correction: CorrectionEvent; wallets: Wallet[]; target: Credit | Lesson | Booking }
export interface Submission { id: number; exercises: Exercise[]; note: string; submitted_at: string | null; feedback: string; reviewed_at: string | null; updated_at: string }
export interface Plan { id: number; title: string; due_date: string; exercises: Exercise[]; note: string; booking_id: number | null; status: 'pending' | 'draft' | 'submitted' | 'reviewed'; student?: Student; submission: Submission | null; source_corrections: CorrectionEvent[] }
export interface Attendance { period: string; scheduled_attended: number; scheduled_missed: number; scheduled_cancelled: number; pending: number; direct_attended: number; scheduled_rate: number | null }
export interface StudentDetail { student: Student; wallets: Wallet[]; attendance: Attendance; username: string | null }
export interface Record { id: number; booking_id: number; exercises: Exercise[]; note: string; updated_at: string }
export interface BookingDetail { booking: Booking; student: Student; record: Record | null }
export interface ScheduleItem extends Course { student_names: string[] }
export interface CoachDashboard {
  today: string
  student_count: number
  booking_count: number
  sessions: ScheduleItem[]
  next_session: ScheduleItem | null
  expiring: { student: Student; kind: Kind; expires_on: string; units: number }[]
  pending_count: number
  pending: { submission_id: number; plan_id: number; student_name: string; title: string }[]
  unconfirmed_count: number
  unconfirmed: Booking[]
  recorded_today: number
  recent_lessons: Lesson[]
}
export interface StudentDashboard {
  today: string
  student: Student
  wallets: Wallet[]
  upcoming: Booking[]
  plans: Plan[]
  completed_count: number
  recent_lessons: Lesson[]
  week: TrainingSummary & { dates: string[] }
  latest_feedback: { plan_id: number; title: string; feedback: string; reviewed_at: string } | null
}
export interface LessonShortcuts {
  recent: Student[]
  groups: { id: MuscleGroup; exercises: string[] }[]
}
export interface WaitlistEntry { id: number; status: 'waiting' | 'promoted' | 'cancelled'; session: Course; student?: Student; created_at: string; position: number | null; promoted_at: string | null; booking_id: number | null }
export interface MonthlyReport { month: string; scheduled_attended: number; scheduled_missed: number; scheduled_cancelled: number; pending: number; direct_attended: number; waitlist_promoted: number; credit_expired: number; scheduled_rate: number; scheduled_denominator: number }
export interface BatchResult { items: Lesson[]; wallets: { student_id: number; wallets: Wallet[] }[] }

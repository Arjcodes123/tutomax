// Parent dashboard (S2-17, FR-5.1, 5.4, 5.5, screens 43 to 47). Contract section 20.2 and 20.3 (Javeria, built Day 8).
import { api } from '../api/client'
import type { StudentDashboard } from '../student/api'

export interface ParentChild {
  id: number
  full_name: string
  class_names: string[]
}

/** The student dashboard of contract 19 for one child, plus the current grades (20.3). */
export interface ChildDashboard extends StudentDashboard {
  grades: { score: number; title: string; class_name: string; term_name: string | null; remark: string | null; recorded_at: string }[]
}

export const parentApi = {
  children: () => api<{ children: ParentChild[] }>('/parent/children'),
  dashboard: (childId: number) => api<ChildDashboard>(`/parent/children/${childId}/dashboard`),
}

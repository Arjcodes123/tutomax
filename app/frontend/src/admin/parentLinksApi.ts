// Link a parent who already has an account to a child (contract 20.1), list links, remove a link.
import { api } from '../api/client'

export interface ParentOption {
  id: number
  full_name: string
  email: string
  children: { id: number; full_name: string }[]
}

export interface ParentLink {
  id: number
  parent: { id: number; full_name: string; email: string }
  child: { id: number; full_name: string; email: string }
  created_at: string
}

export const parentLinksApi = {
  parents: () => api<{ parents: ParentOption[] }>('/admin/parents'),
  list: () => api<{ links: ParentLink[] }>('/admin/parent-links'),
  create: (body: { parent_user_id: number; child_user_id: number }) => api<ParentLink>('/admin/parent-links', { body }),
  remove: (id: number) => api<void>(`/admin/parent-links/${id}`, { method: 'DELETE' }),
}

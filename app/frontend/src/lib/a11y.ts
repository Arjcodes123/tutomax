import { useEffect, useRef } from 'react'

/** Sets the browser tab title and announces page changes to screen readers (single page app). */
export function usePageTitle(title: string) {
  useEffect(() => {
    document.title = `${title} | Tutomax`
    return () => {
      document.title = 'Tutomax' // pages that set no title of their own (e.g. the teacher area) must not inherit ours
    }
  }, [title])
}

/** After a failed submit, move focus to the first invalid field so keyboard and screen reader users land on the problem. */
export function focusFirstInvalid(root: ParentNode = document) {
  const el = root.querySelector<HTMLElement>('[aria-invalid="true"]')
  el?.focus()
}

/** Ref for a panel that replaces the form (success, invalid link). Focus moves to it so the change is not silent. */
export function useFocusOnMount<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  useEffect(() => {
    ref.current?.focus()
  }, [])
  return ref
}

/** Focus the first invalid input whenever a new set of field errors appears. */
export function useFocusOnErrors(errors: unknown) {
  useEffect(() => {
    if (errors && (typeof errors === 'string' || Object.keys(errors as object).length)) focusFirstInvalid()
  }, [errors])
}

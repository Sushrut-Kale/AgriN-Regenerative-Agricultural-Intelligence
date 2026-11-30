import * as Dialog from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'

export const Sheet = Dialog.Root
export const SheetTrigger = Dialog.Trigger
export const SheetTitle = Dialog.Title
export const SheetDescription = Dialog.Description

export function SheetContent({ children, className, closeLabel, ...props }) {
  return (
    <Dialog.Portal>
      <Dialog.Overlay className="fixed inset-0 z-60 bg-black/45" />
      <Dialog.Content
        className={cn('fixed inset-x-0 bottom-0 z-70 mx-auto max-h-[85dvh] max-w-lg overflow-y-auto rounded-t-xl bg-[#F7F7F2] p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))] text-[#171814] shadow-lg sm:bottom-auto sm:top-[10dvh] sm:rounded-xl dark:bg-[#222b23] dark:text-white', className)}
        {...props}
      >
        <Dialog.Close className="absolute right-3 top-3 grid size-10 place-items-center rounded-md focus-visible:outline-2" aria-label={closeLabel}>
          <X size={20} />
        </Dialog.Close>
        {children}
      </Dialog.Content>
    </Dialog.Portal>
  )
}

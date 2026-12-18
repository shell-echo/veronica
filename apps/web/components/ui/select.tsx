import * as React from 'react';
import { ChevronDown } from 'lucide-react';
import { cn } from '@/lib/utils';

function NativeSelect({ className, style, ...props }: React.ComponentProps<'select'>) {
  return (
    <div className={cn('relative inline-flex h-9 w-full min-w-0 items-center text-sm', className)}>
      <select
        data-slot="select"
        style={{ fontFamily: 'inherit', fontSize: 'inherit', ...style }}
        className="border-input bg-background text-foreground hover:border-ring/60 focus-visible:border-ring focus-visible:ring-ring/50 block h-full w-full min-w-0 cursor-pointer appearance-none truncate rounded-md border py-1 pl-3 pr-9 leading-tight shadow-xs transition-[color,box-shadow,border-color] outline-none focus-visible:ring-[3px] disabled:cursor-not-allowed disabled:opacity-50"
        {...props}
      />
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-[1px] right-[1px] flex items-center rounded-r-[calc(var(--radius-md)-1px)] bg-gradient-to-l from-background from-65% via-background/95 via-82% to-transparent pl-5 pr-2.5 text-muted-foreground"
      >
        <ChevronDown className="size-3.5 shrink-0" />
      </span>
    </div>
  );
}

export { NativeSelect };

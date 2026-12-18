import * as React from 'react';
import { cn } from '@/lib/utils';

function NativeSelect({ className, ...props }: React.ComponentProps<'select'>) {
  return (
    <select
      data-slot="select"
      className={cn(
        'border-input bg-background text-foreground hover:border-ring/60 focus-visible:border-ring focus-visible:ring-ring/50 block h-9 w-full cursor-pointer appearance-none truncate rounded-md border py-1 pl-3 pr-9 text-sm leading-tight shadow-xs transition-[color,box-shadow,border-color] outline-none focus-visible:ring-[3px] disabled:cursor-not-allowed disabled:opacity-50',
        className,
      )}
      {...props}
    />
  );
}

export { NativeSelect };

import { Suspense, type ReactNode } from "react";
import { QueryErrorResetBoundary } from "@tanstack/react-query";
import { ErrorBoundary } from "react-error-boundary";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";

export function Section({ children, height = "h-40" }: { children: ReactNode; height?: string }) {
  return (
    <QueryErrorResetBoundary>
      {({ reset }) => (
        <ErrorBoundary
          onReset={reset}
          fallbackRender={({ error, resetErrorBoundary }) => (
            <div className="rounded-lg border border-destructive/40 p-4 text-sm">
              <p className="font-medium text-destructive">Could not load this panel.</p>
              <p className="text-muted-foreground mt-1 break-all">{String((error as Error)?.message ?? error)}</p>
              <Button size="sm" variant="outline" className="mt-2" onClick={resetErrorBoundary}>
                Retry
              </Button>
            </div>
          )}
        >
          <Suspense fallback={<Skeleton className={`${height} w-full`} />}>{children}</Suspense>
        </ErrorBoundary>
      )}
    </QueryErrorResetBoundary>
  );
}

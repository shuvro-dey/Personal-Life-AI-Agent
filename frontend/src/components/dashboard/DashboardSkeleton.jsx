import React from "react";

export function DashboardSkeleton() {
  return (
    <div className="space-y-7 animate-pulse">
      {/* Header Skeleton */}
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4 pb-6 border-b border-edge-light dark:border-edge-dark">
        <div className="space-y-2.5">
          <div className="h-3.5 w-40 bg-stone-200 dark:bg-stone-800 rounded" />
          <div className="h-9 w-72 bg-stone-200 dark:bg-stone-800 rounded" />
          <div className="h-3.5 w-56 bg-stone-200 dark:bg-stone-800 rounded" />
        </div>
        <div className="flex items-center gap-2">
          <div className="h-9 w-9 bg-stone-200 dark:bg-stone-800 rounded-element" />
          <div className="h-9 w-14 bg-stone-200 dark:bg-stone-800 rounded-element" />
          <div className="h-9 w-9 bg-stone-200 dark:bg-stone-800 rounded-element" />
          <div className="h-9 w-24 bg-stone-200 dark:bg-stone-800 rounded-element" />
        </div>
      </div>

      {/* Quick Actions + Overview Band */}
      <div className="flex flex-wrap gap-2">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-9 w-32 bg-stone-200 dark:bg-stone-800 rounded-element" />
        ))}
      </div>

      <div className="h-28 rounded-card bg-stone-200/70 dark:bg-stone-800/70" />

      {/* Asymmetric Two-Column Workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-7 space-y-8">
          <div className="h-56 rounded-card-lg bg-stone-200/70 dark:bg-stone-800/70" />
          <div className="h-64 rounded-card bg-stone-200/70 dark:bg-stone-800/70" />
        </div>
        <div className="lg:col-span-5 space-y-6">
          <div className="h-52 rounded-card bg-stone-200/70 dark:bg-stone-800/70" />
          <div className="h-64 rounded-card bg-stone-200/70 dark:bg-stone-800/70" />
        </div>
      </div>
    </div>
  );
}

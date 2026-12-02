import React from 'react';
import { LucideIcon } from 'lucide-react';

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: React.ReactNode;
  minHeight?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon: Icon,
  title,
  description,
  action,
  minHeight = 'min-h-[340px]',
}) => {
  return (
    <div
      className={`h-full ${minHeight} border border-dashed border-[#1E2B4D] rounded-2xl flex flex-col items-center justify-center p-8 text-center space-y-3 bg-[#0A1022]/80`}
    >
      <div className="h-12 w-12 rounded-2xl bg-[#121D3A] border border-[#243258] flex items-center justify-center text-slate-400">
        <Icon className="h-6 w-6" />
      </div>
      <div className="space-y-1 max-w-sm">
        <p className="text-sm font-semibold text-slate-200">{title}</p>
        <p className="text-xs text-slate-500 leading-relaxed">{description}</p>
      </div>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
};

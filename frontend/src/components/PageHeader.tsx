import React from 'react';
import { LucideIcon } from 'lucide-react';

interface PageHeaderProps {
  eyebrow: string;
  title: string;
  description: string;
  icon: LucideIcon;
  eyebrowColor?: string;
  actions?: React.ReactNode;
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  eyebrow,
  title,
  description,
  icon: Icon,
  eyebrowColor = 'text-[#00E5FF]',
  actions,
}) => {
  return (
    <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
      <div className="space-y-1.5">
        <div className={`inline-flex items-center gap-2 text-[11px] font-mono uppercase tracking-wider ${eyebrowColor}`}>
          <Icon className="h-3.5 w-3.5" />
          <span>{eyebrow}</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">{title}</h1>
        <p className="text-xs text-slate-400 max-w-2xl leading-relaxed">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5 flex-shrink-0">{actions}</div>}
    </div>
  );
};

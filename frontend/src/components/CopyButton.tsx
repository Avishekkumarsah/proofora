import React, { useState } from 'react';
import { Copy, Check } from 'lucide-react';
import { useToast } from './Toast';

interface CopyButtonProps {
  value: string;
  label?: string;
  toastMessage?: string;
  className?: string;
}

export const CopyButton: React.FC<CopyButtonProps> = ({
  value,
  label,
  toastMessage = 'Copied to clipboard',
  className = '',
}) => {
  const [copied, setCopied] = useState(false);
  const { showToast } = useToast();

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      showToast(toastMessage, 'success');
      setTimeout(() => setCopied(false), 1500);
    } catch {
      showToast('Clipboard access denied', 'error');
    }
  };

  return (
    <button
      type="button"
      onClick={handleCopy}
      title="Copy to clipboard"
      className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-lg bg-[#152140] hover:bg-[#1C2B52] border border-[#26355D] text-[11px] text-slate-300 hover:text-white transition-colors ${className}`}
    >
      {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
      {label && <span>{copied ? 'Copied' : label}</span>}
    </button>
  );
};

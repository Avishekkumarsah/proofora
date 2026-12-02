import React from 'react';
import { Download, ExternalLink, FileText, X } from 'lucide-react';

interface PdfPreviewModalProps {
  preview: { url: string; filename: string } | null;
  onClose: () => void;
  onDownload: () => void;
}

export const PdfPreviewModal: React.FC<PdfPreviewModalProps> = ({
  preview,
  onClose,
  onDownload,
}) => {
  if (!preview) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-4xl rounded-2xl border border-[#252A54] bg-[#0B0E24] shadow-2xl overflow-hidden flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-3.5 border-b border-[#1E2347] flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 min-w-0">
            <FileText className="h-4 w-4 text-[#00E5FF] flex-shrink-0" />
            <span className="text-xs font-mono font-semibold text-white truncate">
              {preview.filename}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <a
              href={preview.url}
              target="_blank"
              rel="noopener noreferrer"
              className="verity-btn-secondary py-1.5 text-slate-200"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              <span>Open Tab</span>
            </a>
            <button type="button" onClick={onDownload} className="verity-btn-primary py-1.5">
              <Download className="h-3.5 w-3.5" />
              <span>Download PDF</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#191E48]"
              title="Close"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
        <iframe src={preview.url} title={preview.filename} className="w-full h-[76vh] bg-white" />
      </div>
    </div>
  );
};

import React, { useId, useState, useEffect } from 'react';
import { UploadCloud, FileText, X } from 'lucide-react';

interface FileDropzoneProps {
  file: File | null;
  onFileSelect: (file: File | null) => void;
  accept?: string;
  label?: string;
  hint?: string;
  showImagePreview?: boolean;
  compact?: boolean;
}

export const FileDropzone: React.FC<FileDropzoneProps> = ({
  file,
  onFileSelect,
  accept,
  label = 'Click to upload or drag & drop',
  hint = 'Max 200 MB',
  showImagePreview = true,
  compact = false,
}) => {
  const inputId = useId();
  const [dragActive, setDragActive] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  useEffect(() => {
    if (showImagePreview && file && file.type.startsWith('image/')) {
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      return () => URL.revokeObjectURL(url);
    }
    setPreviewUrl(null);
  }, [file, showImagePreview]);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onFileSelect(e.dataTransfer.files[0]);
    }
  };

  return (
    <div className="space-y-3">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        onClick={() => document.getElementById(inputId)?.click()}
        className={`border-2 border-dashed rounded-xl text-center cursor-pointer transition-all bg-[#091127] ${
          compact ? 'p-3' : 'p-5'
        } ${
          dragActive
            ? 'border-[#00E5FF] bg-[#00E5FF]/5'
            : 'border-[#26355D] hover:border-[#00E5FF]/60'
        }`}
      >
        <input
          id={inputId}
          type="file"
          accept={accept}
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.[0]) {
              onFileSelect(e.target.files[0]);
            }
          }}
        />
        <div className={compact ? 'flex items-center justify-center gap-3 text-left' : 'space-y-2'}>
          <div className={`${compact ? 'h-8 w-8' : 'h-10 w-10 mx-auto'} rounded-full bg-[#14203D] border border-[#26355D] flex items-center justify-center text-[#00E5FF] flex-shrink-0`}>
            <UploadCloud className={compact ? 'h-4 w-4' : 'h-5 w-5'} />
          </div>
          <div>
            <p className="text-xs text-slate-300">
              <span className="font-semibold text-[#00E5FF]">{label}</span>
            </p>
            <p className="text-[11px] text-slate-500">{hint}</p>
          </div>
        </div>
      </div>

      {file && (
        <div className="p-3 rounded-xl bg-[#14203D] border border-[#26355D] space-y-2.5">
          <div className="flex items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2 min-w-0">
              <FileText className="h-4 w-4 text-[#00E5FF] flex-shrink-0" />
              <span className="font-medium text-white truncate">{file.name}</span>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <span className="font-mono text-[11px] text-slate-400">
                {file.size >= 1024 * 1024
                  ? `${(file.size / (1024 * 1024)).toFixed(2)} MB`
                  : `${Math.max(1, Math.round(file.size / 1024))} KB`}
              </span>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  onFileSelect(null);
                }}
                className="p-1 rounded-md text-slate-400 hover:text-white hover:bg-[#1E2E57] transition-colors"
                title="Remove file"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
          {previewUrl && (
            <div className="rounded-lg overflow-hidden border border-[#26355D] max-h-44 flex items-center justify-center bg-black/40">
              <img src={previewUrl} alt="Selected preview" className="max-h-44 object-contain" />
            </div>
          )}
        </div>
      )}
    </div>
  );
};

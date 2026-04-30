import type { SaveRequest, SaveResponse, UploadResponse } from './types';

export async function uploadDocument(file: File): Promise<UploadResponse> {
  const fd = new FormData();
  fd.append('file', file);
  const res = await fetch('/api/v1/documents/upload', { method: 'POST', body: fd });
  if (!res.ok) throw new Error(`Upload failed: ${res.status} ${await res.text()}`);
  return res.json();
}

export async function saveDocument(req: SaveRequest): Promise<SaveResponse> {
  const res = await fetch('/api/v1/documents/save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
  if (!res.ok) throw new Error(`Save failed: ${res.status} ${await res.text()}`);
  return res.json();
}

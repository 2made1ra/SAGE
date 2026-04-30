import { useState } from 'react';
import { saveDocument, uploadDocument } from './api';
import { FIELD_LABELS, FIELD_ORDER, type ContractFields, type UploadResponse } from './types';

type Status = 'idle' | 'uploading' | 'ready' | 'saving' | 'saved';

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<Status>('idle');
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [fields, setFields] = useState<ContractFields | null>(null);
  const [summary, setSummary] = useState<string>('');
  const [savedId, setSavedId] = useState<number | null>(null);

  const onUpload = async () => {
    if (!file) return;
    setError(null);
    setSavedId(null);
    setStatus('uploading');
    try {
      const r = await uploadDocument(file);
      setResult(r);
      setFields(r.fields);
      setSummary(r.summary ?? '');
      setStatus('ready');
    } catch (e) {
      setError((e as Error).message);
      setStatus('idle');
    }
  };

  const onSave = async () => {
    if (!result || !fields) return;
    setStatus('saving');
    setError(null);
    try {
      const r = await saveDocument({
        fields,
        summary: summary || null,
        document_kind: result.document_kind,
        source_filename: result.source_filename,
      });
      setSavedId(r.id);
      setStatus('saved');
    } catch (e) {
      setError((e as Error).message);
      setStatus('ready');
    }
  };

  const updateField = (key: keyof ContractFields, value: string) => {
    if (!fields) return;
    setFields({ ...fields, [key]: value === '' ? null : value });
  };

  return (
    <div className="container">
      <h1>bob — извлечение полей из договоров</h1>

      <div className="card">
        <div className="upload-row">
          <input
            type="file"
            accept=".pdf,.doc,.docx,.rtf,.odt"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            disabled={status === 'uploading'}
          />
          <button onClick={onUpload} disabled={!file || status === 'uploading'}>
            {status === 'uploading' && <span className="spinner" />}
            Загрузить
          </button>
        </div>
        {status === 'uploading' && (
          <div className="meta" style={{ marginTop: 12 }}>
            Обработка может занять несколько минут (OCR + локальная LLM).
          </div>
        )}
        {error && <div className="error">{error}</div>}
      </div>

      {result && fields && (
        <>
          <div className="card">
            <div className="meta">
              <span>Файл: <strong>{result.source_filename}</strong></span>
              <span>Страниц: {result.source_pages}</span>
              <span className="badge">
                {result.document_kind === 'scan' ? 'Скан (OCR)' : 'Текстовый PDF'}
              </span>
              {result.partial && <span className="badge warn">Извлечено частично</span>}
            </div>
          </div>

          <div className="card">
            <h2>Поля</h2>
            <div className="fields-grid">
              {FIELD_ORDER.map((key) => (
                <div className="field" key={key}>
                  <label>{FIELD_LABELS[key]}</label>
                  <input
                    type="text"
                    value={fields[key] ?? ''}
                    onChange={(e) => updateField(key, e.target.value)}
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <h2>Саммари</h2>
            <textarea value={summary} onChange={(e) => setSummary(e.target.value)} />
          </div>

          <div className="card">
            <button onClick={onSave} disabled={status === 'saving'}>
              {status === 'saving' && <span className="spinner" />}
              Сохранить в базу
            </button>
            {savedId !== null && (
              <span className="success" style={{ marginLeft: 12 }}>
                Сохранено, id = {savedId}
              </span>
            )}
          </div>
        </>
      )}
    </div>
  );
}

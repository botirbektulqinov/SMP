import axios from "axios";
import type { ChangeEvent } from "react";
import { useRef, useState } from "react";

import { api } from "../api/client";
import type { ImportedTestPreview } from "../types";

interface ImportQuestionsPanelProps {
  onImported: (preview: ImportedTestPreview) => void;
}

export function ImportQuestionsPanel({ onImported }: ImportQuestionsPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function handleImport(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }

    setIsImporting(true);
    setError("");
    setMessage("");

    try {
      const formData = new FormData();
      formData.append("file", file);
      const response = await api.post<ImportedTestPreview>("/tests/import", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      onImported(response.data);
      setMessage(`${response.data.detected_question_count} ta savol import qilindi.`);
    } catch (importError) {
      if (axios.isAxiosError(importError)) {
        setError(importError.response?.data?.detail ?? "Faylni import qilib bo'lmadi.");
      } else {
        setError("Faylni import qilib bo'lmadi.");
      }
    } finally {
      setIsImporting(false);
      if (inputRef.current) {
        inputRef.current.value = "";
      }
    }
  }

  return (
    <article className="panel import-panel">
      <div>
        <span className="eyebrow">Auto Import</span>
        <h3>TXT, DOCX, PDF yoki rasmdan savollarni oling</h3>
        <p>
          Matnda `Question:`, `A)`, `B)`, `Answer:` satrlari bo'lsa parser ajratadi. Rasm
          yuklanganda OCR orqali matn olinadi.
        </p>
      </div>

      <label className="upload-tile">
        <input
          ref={inputRef}
          type="file"
          accept=".txt,.docx,.pdf,.png,.jpg,.jpeg,.bmp,.webp,.tiff,.tif"
          onChange={handleImport}
          disabled={isImporting}
        />
        <span>{isImporting ? "Import qilinmoqda..." : "Fayl tanlang"}</span>
      </label>

      {message ? <p className="banner banner--success">{message}</p> : null}
      {error ? <p className="banner banner--error">{error}</p> : null}
    </article>
  );
}


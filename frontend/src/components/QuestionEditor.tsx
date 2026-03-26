import type { ChangeEvent } from "react";
import { memo } from "react";

import type { Question } from "../types";

interface QuestionEditorProps {
  index: number;
  question: Question;
  onChange: (question: Question) => void;
  onRemove: () => void;
}

async function readFileAsDataUrl(file: File): Promise<string> {
  return await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(new Error("Rasmni o'qib bo'lmadi."));
    reader.readAsDataURL(file);
  });
}

export const QuestionEditor = memo(function QuestionEditor({
  index,
  question,
  onChange,
  onRemove,
}: QuestionEditorProps) {
  function updateOption(optionIndex: number, value: string) {
    const nextOptions = question.options.map((option, currentIndex) =>
      currentIndex === optionIndex ? value : option,
    );
    onChange({ ...question, options: nextOptions });
  }

  function addOption() {
    if (question.options.length >= 8) {
      return;
    }
    onChange({ ...question, options: [...question.options, ""] });
  }

  function removeOption(optionIndex: number) {
    if (question.options.length <= 2) {
      return;
    }

    const nextOptions = question.options.filter((_, currentIndex) => currentIndex !== optionIndex);
    const nextAnswer =
      question.answer >= nextOptions.length ? nextOptions.length - 1 : question.answer;

    onChange({ ...question, options: nextOptions, answer: nextAnswer });
  }

  async function handleImageChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    const imageData = await readFileAsDataUrl(file);
    onChange({ ...question, image_data: imageData });
  }

  return (
    <article className="panel question-editor">
      <div className="question-editor__header">
        <div>
          <span className="eyebrow">Question {index + 1}</span>
          <h3>Manual savol editori</h3>
        </div>
        <button className="ghost-button" type="button" onClick={onRemove}>
          Olib tashlash
        </button>
      </div>

      <div className="form-row">
        <label className="field">
          <span>Topic</span>
          <input
            type="text"
            value={question.topic}
            onChange={(event) => onChange({ ...question, topic: event.target.value })}
            placeholder="Arrays, Grammar, Algebra"
          />
        </label>
        <label className="field">
          <span>Correct option</span>
          <input type="text" value={String.fromCharCode(65 + question.answer)} readOnly />
        </label>
      </div>

      <label className="field">
        <span>Prompt</span>
        <textarea
          rows={3}
          value={question.question}
          onChange={(event) => onChange({ ...question, question: event.target.value })}
          placeholder="Savol matni"
        />
      </label>

      <label className="field">
        <span>Explanation</span>
        <textarea
          rows={2}
          value={question.explanation ?? ""}
          onChange={(event) => onChange({ ...question, explanation: event.target.value })}
          placeholder="Ixtiyoriy izoh yoki korsatma"
        />
      </label>

      <label className="upload-inline">
        <span>Savol rasmi</span>
        <input type="file" accept="image/*" onChange={handleImageChange} />
      </label>

      {question.image_data ? (
        <div className="image-preview">
          <img src={question.image_data} alt={`Question ${index + 1}`} />
          <button
            className="ghost-button"
            type="button"
            onClick={() => onChange({ ...question, image_data: null })}
          >
            Rasmni olib tashlash
          </button>
        </div>
      ) : null}

      <div className="field-stack">
        {question.options.map((option, optionIndex) => (
          <div className="option-row" key={`${index}-${optionIndex}`}>
            <label className="field option-row__input">
              <span>Option {optionIndex + 1}</span>
              <input
                type="text"
                value={option}
                onChange={(event) => updateOption(optionIndex, event.target.value)}
                placeholder="Variant matni"
              />
            </label>
            <label className="option-row__answer">
              <span>Correct</span>
              <input
                type="radio"
                checked={question.answer === optionIndex}
                onChange={() => onChange({ ...question, answer: optionIndex })}
              />
            </label>
            <button className="ghost-button" type="button" onClick={() => removeOption(optionIndex)}>
              Delete
            </button>
          </div>
        ))}
      </div>

      <button className="ghost-button" type="button" onClick={addOption}>
        Variant qo'shish
      </button>
    </article>
  );
});

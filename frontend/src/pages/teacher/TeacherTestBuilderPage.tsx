import axios from "axios";
import { useEffect, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { api } from "../../api/client";
import { ImportQuestionsPanel } from "../../components/ImportQuestionsPanel";
import { QuestionEditor } from "../../components/QuestionEditor";
import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";
import type { ImportedTestPreview, Question } from "../../types";

interface TestFormState {
  title: string;
  duration_minutes: string;
  active_from: string;
  active_until: string;
  group_id: string;
  questions_json: Question[];
}

function createEmptyQuestion(): Question {
  return {
    question: "",
    options: ["", "", "", ""],
    answer: 0,
    topic: "General",
    explanation: "",
    image_data: null,
  };
}

function createInitialTestFormState(): TestFormState {
  return {
    title: "",
    duration_minutes: "30",
    active_from: "",
    active_until: "",
    group_id: "",
    questions_json: [createEmptyQuestion()],
  };
}

function toLocalInputValue(isoValue: string) {
  const date = new Date(isoValue);
  const offset = date.getTimezoneOffset();
  const adjusted = new Date(date.getTime() - offset * 60000);
  return adjusted.toISOString().slice(0, 16);
}

export function TeacherTestBuilderPage() {
  const { tests, groups, refreshWorkspace, setError } = useTeacherWorkspace();
  const { testId } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState<TestFormState>(createInitialTestFormState);
  const [message, setMessage] = useState("");
  const [localError, setLocalError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const editingTest = tests.find((item) => String(item.id) === testId);

  useEffect(() => {
    if (!editingTest) {
      setForm(createInitialTestFormState());
      return;
    }

    setForm({
      title: editingTest.title,
      duration_minutes: String(editingTest.duration_minutes),
      active_from: toLocalInputValue(editingTest.active_from),
      active_until: toLocalInputValue(editingTest.active_until),
      group_id: editingTest.group_id ? String(editingTest.group_id) : "",
      questions_json: editingTest.questions_json.map((question) => ({
        question: question.question,
        options: [...question.options],
        answer: question.answer,
        topic: question.topic,
        explanation: question.explanation ?? "",
        image_data: question.image_data ?? null,
      })),
    });
  }, [editingTest]);

  function updateQuestion(index: number, question: Question) {
    setForm((current) => ({
      ...current,
      questions_json: current.questions_json.map((item, currentIndex) =>
        currentIndex === index ? question : item,
      ),
    }));
  }

  function addQuestion() {
    setForm((current) => ({
      ...current,
      questions_json: [...current.questions_json, createEmptyQuestion()],
    }));
  }

  function removeQuestion(index: number) {
    setForm((current) => ({
      ...current,
      questions_json:
        current.questions_json.length === 1
          ? current.questions_json
          : current.questions_json.filter((_, currentIndex) => currentIndex !== index),
    }));
  }

  function applyImportedQuestions(preview: ImportedTestPreview) {
    setForm((current) => ({
      ...current,
      title: current.title || preview.title,
      questions_json: preview.questions_json.length ? preview.questions_json : current.questions_json,
    }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLocalError("");
    setError("");
    setMessage("");
    setIsSubmitting(true);

    const payload = {
      title: form.title,
      duration_minutes: Number(form.duration_minutes),
      active_from: new Date(form.active_from).toISOString(),
      active_until: new Date(form.active_until).toISOString(),
      group_id: form.group_id ? Number(form.group_id) : null,
      questions_json: form.questions_json,
    };

    try {
      if (editingTest) {
        await api.put(`/tests/${editingTest.id}`, payload);
        setMessage("Test yangilandi.");
      } else {
        await api.post("/tests", payload);
        setMessage("Test yaratildi.");
      }
      await refreshWorkspace({ showLoading: false });
      navigate("/dashboard/tests");
    } catch (submissionError) {
      if (axios.isAxiosError(submissionError)) {
        setLocalError(submissionError.response?.data?.detail ?? "Testni saqlab bo'lmadi.");
      } else {
        setLocalError("Testni saqlab bo'lmadi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">{editingTest ? "Edit Test" : "New Test"}</span>
          <h1>{editingTest ? editingTest.title : "Yangi test yaratish"}</h1>
          <p>Manual builder yoki import orqali MCQ test tayyorlash.</p>
        </div>
      </section>

      {message ? <p className="banner banner--success">{message}</p> : null}
      {localError ? <p className="banner banner--error">{localError}</p> : null}

      <ImportQuestionsPanel onImported={applyImportedQuestions} />

      <form className="panel section-panel form-panel" onSubmit={handleSubmit}>
        <div className="form-row">
          <label className="field">
            <span>Title</span>
            <input
              type="text"
              value={form.title}
              onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))}
              required
            />
          </label>
          <label className="field">
            <span>Duration</span>
            <input
              type="number"
              min={1}
              max={240}
              value={form.duration_minutes}
              onChange={(event) =>
                setForm((current) => ({ ...current, duration_minutes: event.target.value }))
              }
              required
            />
          </label>
          <label className="field">
            <span>Group</span>
            <select
              value={form.group_id}
              onChange={(event) => setForm((current) => ({ ...current, group_id: event.target.value }))}
            >
              <option value="">No group schedule</option>
              {groups.map((group) => (
                <option key={group.id} value={group.id}>
                  {group.name} ({group.weekday_name})
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="form-row">
          <label className="field">
            <span>Active from</span>
            <input
              type="datetime-local"
              value={form.active_from}
              onChange={(event) => setForm((current) => ({ ...current, active_from: event.target.value }))}
              required
            />
          </label>
          <label className="field">
            <span>Active until</span>
            <input
              type="datetime-local"
              value={form.active_until}
              onChange={(event) => setForm((current) => ({ ...current, active_until: event.target.value }))}
              required
            />
          </label>
        </div>

        <div className="field-stack">
          {form.questions_json.map((question, index) => (
            <QuestionEditor
              key={`question-${index}`}
              index={index}
              question={question}
              onChange={(nextQuestion) => updateQuestion(index, nextQuestion)}
              onRemove={() => removeQuestion(index)}
            />
          ))}
        </div>

        <div className="button-row">
          <button className="ghost-button" type="button" onClick={addQuestion}>
            Savol qo'shish
          </button>
          <button className="primary-button" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Saqlanmoqda..." : editingTest ? "Yangilash" : "Test yaratish"}
          </button>
        </div>
      </form>
    </section>
  );
}


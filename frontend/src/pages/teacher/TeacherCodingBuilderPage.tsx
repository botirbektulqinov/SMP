import axios from "axios";
import { useEffect, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { api } from "../../api/client";
import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";
import type { CodingChallenge, CodingTestCase } from "../../types";
import { handlePythonEditorKeyDown } from "../../utils/codeEditor";

interface ChallengeFormState {
  title: string;
  description: string;
  function_name: string;
  starter_code: string;
  duration_minutes: string;
  active_from: string;
  active_until: string;
  group_id: string;
  test_cases_json: CodingTestCase[];
}

function createEmptyTestCase(): CodingTestCase {
  return {
    input: "",
    expected_output: "",
    is_hidden: false,
  };
}

function createInitialFormState(): ChallengeFormState {
  return {
    title: "",
    description: "",
    function_name: "solve",
    starter_code: "def solve(nums):\n    pass\n",
    duration_minutes: "30",
    active_from: "",
    active_until: "",
    group_id: "",
    test_cases_json: [createEmptyTestCase()],
  };
}

function toLocalInputValue(isoValue: string) {
  const date = new Date(isoValue);
  const offset = date.getTimezoneOffset();
  const adjusted = new Date(date.getTime() - offset * 60000);
  return adjusted.toISOString().slice(0, 16);
}

export function TeacherCodingBuilderPage() {
  const { challengeId } = useParams();
  const navigate = useNavigate();
  const { codingChallenges, groups, refreshWorkspace, setError } = useTeacherWorkspace();
  const [form, setForm] = useState<ChallengeFormState>(createInitialFormState);
  const [loadedChallenge, setLoadedChallenge] = useState<CodingChallenge | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [localError, setLocalError] = useState("");

  const editingChallenge = loadedChallenge ?? codingChallenges.find((item) => String(item.id) === challengeId) ?? null;

  useEffect(() => {
    async function loadChallenge() {
      if (!challengeId) {
        setLoadedChallenge(null);
        return;
      }

      try {
        const response = await api.get<CodingChallenge>(`/coding-challenges/${challengeId}`);
        setLoadedChallenge(response.data);
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setLocalError(loadError.response?.data?.detail ?? "Challenge yuklanmadi.");
        } else {
          setLocalError("Challenge yuklanmadi.");
        }
      }
    }

    void loadChallenge();
  }, [challengeId]);

  useEffect(() => {
    if (!editingChallenge) {
      setForm(createInitialFormState());
      return;
    }

    setForm({
      title: editingChallenge.title,
      description: editingChallenge.description,
      function_name: editingChallenge.function_name,
      starter_code: editingChallenge.starter_code,
      duration_minutes: String(editingChallenge.duration_minutes),
      active_from: toLocalInputValue(editingChallenge.active_from),
      active_until: toLocalInputValue(editingChallenge.active_until),
      group_id: editingChallenge.group_id ? String(editingChallenge.group_id) : "",
      test_cases_json: editingChallenge.test_cases_json.map((item) => ({ ...item })),
    });
  }, [editingChallenge]);

  function updateCase(index: number, nextCase: CodingTestCase) {
    setForm((current) => ({
      ...current,
      test_cases_json: current.test_cases_json.map((item, currentIndex) =>
        currentIndex === index ? nextCase : item,
      ),
    }));
  }

  function addCase() {
    setForm((current) => ({
      ...current,
      test_cases_json: [...current.test_cases_json, createEmptyTestCase()],
    }));
  }

  function removeCase(index: number) {
    setForm((current) => ({
      ...current,
      test_cases_json:
        current.test_cases_json.length === 1
          ? current.test_cases_json
          : current.test_cases_json.filter((_, currentIndex) => currentIndex !== index),
    }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLocalError("");
    setIsSubmitting(true);

    const payload = {
      title: form.title,
      description: form.description,
      function_name: form.function_name,
      starter_code: form.starter_code,
      duration_minutes: Number(form.duration_minutes),
      active_from: new Date(form.active_from).toISOString(),
      active_until: new Date(form.active_until).toISOString(),
      group_id: form.group_id ? Number(form.group_id) : null,
      test_cases_json: form.test_cases_json,
    };

    try {
      if (editingChallenge) {
        const response = await api.put<CodingChallenge>(`/coding-challenges/${editingChallenge.id}`, payload);
        setLoadedChallenge(response.data);
      } else {
        await api.post("/coding-challenges", payload);
      }
      await refreshWorkspace({ showLoading: false });
      navigate("/dashboard/coding");
    } catch (submissionError) {
      if (axios.isAxiosError(submissionError)) {
        setLocalError(submissionError.response?.data?.detail ?? "Challenge saqlanmadi.");
      } else {
        setLocalError("Challenge saqlanmadi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">{editingChallenge ? "Edit Coding" : "New Coding"}</span>
          <h1>{editingChallenge ? editingChallenge.title : "Python coding challenge yaratish"}</h1>
          <p>Masala, starter code va visible/hidden testcase'larni kiriting.</p>
        </div>
      </section>

      {localError ? <p className="banner banner--error">{localError}</p> : null}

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
            <span>Function name</span>
            <input
              type="text"
              value={form.function_name}
              onChange={(event) => setForm((current) => ({ ...current, function_name: event.target.value }))}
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
          <label className="field">
            <span>Group</span>
            <select
              value={form.group_id}
              onChange={(event) => setForm((current) => ({ ...current, group_id: event.target.value }))}
            >
              <option value="">No group schedule</option>
              {groups.map((group) => (
                <option key={group.id} value={group.id}>
                  {group.name}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label className="field">
          <span>Description</span>
          <textarea
            rows={5}
            value={form.description}
            onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))}
            required
          />
        </label>

        <label className="field">
          <span>Starter code</span>
          <textarea
            rows={10}
            className="code-area"
            value={form.starter_code}
            onChange={(event) => setForm((current) => ({ ...current, starter_code: event.target.value }))}
            onKeyDown={(event) =>
              handlePythonEditorKeyDown(event, (nextValue) =>
                setForm((current) => ({ ...current, starter_code: nextValue })),
              )
            }
            spellCheck={false}
            required
          />
        </label>

        <article className="judge-note">
          <span className="eyebrow">Input rule</span>
          <h3>Default judge call format</h3>
          <p className="muted-copy">
            Agar testcase inputi <code>[1,2,3]</code> bo'lsa, judge <code>{form.function_name}([1,2,3])</code>{" "}
            deb chaqiradi. Bir nechta argument kerak bo'lsa <code>{'{"args":[2,3],"kwargs":{}}'}</code>{" "}
            formatidan foydalaning.
          </p>
        </article>

        <div className="field-stack">
          {form.test_cases_json.map((testCase, index) => (
            <article className="panel mini-panel" key={`case-${index}`}>
              <div className="section-header">
                <div>
                  <span className="eyebrow">Test Case {index + 1}</span>
                  <h3>Input / output</h3>
                </div>
                <button className="ghost-button" type="button" onClick={() => removeCase(index)}>
                  Remove
                </button>
              </div>
              <div className="form-row">
                <label className="field">
                  <span>Input</span>
                  <textarea
                    rows={3}
                    className="code-area"
                    value={testCase.input}
                    onChange={(event) => updateCase(index, { ...testCase, input: event.target.value })}
                    required
                  />
                </label>
                <label className="field">
                  <span>Expected output</span>
                  <textarea
                    rows={3}
                    className="code-area"
                    value={testCase.expected_output}
                    onChange={(event) =>
                      updateCase(index, { ...testCase, expected_output: event.target.value })
                    }
                    required
                  />
                </label>
              </div>
              <label className="field checkbox-field">
                <input
                  type="checkbox"
                  checked={testCase.is_hidden}
                  onChange={(event) => updateCase(index, { ...testCase, is_hidden: event.target.checked })}
                />
                <span>Hidden testcase</span>
              </label>
            </article>
          ))}
        </div>

        <div className="button-row">
          <button className="ghost-button" type="button" onClick={addCase}>
            Testcase qo'shish
          </button>
          <button className="primary-button" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Saqlanmoqda..." : editingChallenge ? "Yangilash" : "Challenge yaratish"}
          </button>
        </div>
      </form>
    </section>
  );
}

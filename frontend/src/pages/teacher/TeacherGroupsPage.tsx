import axios from "axios";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { api } from "../../api/client";
import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";
import type { GroupItem } from "../../types";

interface GroupFormState {
  name: string;
  class_weekday: string;
  starts_on: string;
  ends_on: string;
  timezone: string;
}

const WEEKDAY_OPTIONS = [
  { value: "0", label: "Monday" },
  { value: "1", label: "Tuesday" },
  { value: "2", label: "Wednesday" },
  { value: "3", label: "Thursday" },
  { value: "4", label: "Friday" },
  { value: "5", label: "Saturday" },
  { value: "6", label: "Sunday" },
];

function toIsoDate(date: Date): string {
  return date.toISOString().slice(0, 10);
}

function createInitialGroupFormState(): GroupFormState {
  const now = new Date();
  const endsOn = new Date(now);
  endsOn.setDate(endsOn.getDate() + 60);
  return {
    name: "",
    class_weekday: String(now.getDay() === 0 ? 6 : now.getDay() - 1),
    starts_on: toIsoDate(now),
    ends_on: toIsoDate(endsOn),
    timezone: "Asia/Karachi",
  };
}

export function TeacherGroupsPage() {
  const { groups, isLoading, error, refreshWorkspace, setError } = useTeacherWorkspace();
  const [form, setForm] = useState<GroupFormState>(createInitialGroupFormState);
  const [editingGroupId, setEditingGroupId] = useState<number | null>(null);
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  function resetForm() {
    setForm(createInitialGroupFormState());
    setEditingGroupId(null);
  }

  function beginEdit(group: GroupItem) {
    setEditingGroupId(group.id);
    setForm({
      name: group.name,
      class_weekday: String(group.class_weekday),
      starts_on: group.starts_on,
      ends_on: group.ends_on,
      timezone: group.timezone,
    });
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    setIsSubmitting(true);
    try {
      if (editingGroupId) {
        await api.put(`/groups/${editingGroupId}`, {
          ...form,
          class_weekday: Number(form.class_weekday),
        });
        setMessage("Group yangilandi.");
      } else {
        await api.post("/groups", {
          ...form,
          class_weekday: Number(form.class_weekday),
        });
        setMessage("Group yaratildi.");
      }
      resetForm();
      await refreshWorkspace({ showLoading: false });
    } catch (submissionError) {
      if (axios.isAxiosError(submissionError)) {
        setError(submissionError.response?.data?.detail ?? "Groupni saqlab bo'lmadi.");
      } else {
        setError("Groupni saqlab bo'lmadi.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  async function deleteGroup(groupId: number) {
    setError("");
    setMessage("");
    try {
      await api.delete(`/groups/${groupId}`);
      setMessage("Group o'chirildi.");
      if (editingGroupId === groupId) {
        resetForm();
      }
      await refreshWorkspace({ showLoading: false });
    } catch {
      setError("Groupni o'chirib bo'lmadi.");
    }
  }

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">Groups</span>
          <h1>Guruhlarni boshqarish</h1>
          <p>Teacher guruhlarini yarating va har bir guruh ichidagi student dashboardlarga o'ting.</p>
        </div>
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}
      {message ? <p className="banner banner--success">{message}</p> : null}

      <form className="panel section-panel form-panel" onSubmit={handleSubmit}>
        <div className="section-header">
          <div>
            <span className="eyebrow">{editingGroupId ? "Edit Group" : "Create Group"}</span>
            <h2>Haftalik schedule bilan group</h2>
          </div>
          {editingGroupId ? (
            <button className="ghost-button" type="button" onClick={resetForm}>
              Bekor qilish
            </button>
          ) : null}
        </div>

        <div className="form-row">
          <label className="field">
            <span>Group nomi</span>
            <input
              type="text"
              value={form.name}
              onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
              required
            />
          </label>
          <label className="field">
            <span>Hafta kuni</span>
            <select
              value={form.class_weekday}
              onChange={(event) => setForm((current) => ({ ...current, class_weekday: event.target.value }))}
            >
              {WEEKDAY_OPTIONS.map((weekday) => (
                <option key={weekday.value} value={weekday.value}>
                  {weekday.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="form-row">
          <label className="field">
            <span>Boshlanish sanasi</span>
            <input
              type="date"
              value={form.starts_on}
              onChange={(event) => setForm((current) => ({ ...current, starts_on: event.target.value }))}
              required
            />
          </label>
          <label className="field">
            <span>Tugash sanasi</span>
            <input
              type="date"
              value={form.ends_on}
              onChange={(event) => setForm((current) => ({ ...current, ends_on: event.target.value }))}
              required
            />
          </label>
          <label className="field">
            <span>Timezone</span>
            <input
              type="text"
              value={form.timezone}
              onChange={(event) => setForm((current) => ({ ...current, timezone: event.target.value }))}
              required
            />
          </label>
        </div>

        <button className="primary-button" type="submit" disabled={isSubmitting}>
          {isSubmitting ? "Saqlanmoqda..." : editingGroupId ? "Yangilash" : "Group yaratish"}
        </button>
      </form>

      <section className="panel section-panel">
        <div className="section-header">
          <div>
            <span className="eyebrow">Group List</span>
            <h2>Barcha guruhlar</h2>
          </div>
        </div>
        {isLoading ? <p>Yuklanmoqda...</p> : null}
        <div className="card-grid">
          {groups.map((group) => (
            <article className="test-card enriched-card" key={group.id}>
              <div className="test-card__meta">
                <span className={`status-pill ${group.is_active_today ? "status-pill--live" : ""}`}>
                  {group.is_active_today ? "Bugun active" : "Bugun yopiq"}
                </span>
                <span>{group.tests_count} ta test</span>
              </div>
              <h3>{group.name}</h3>
              <p>
                {group.weekday_name} | {group.timezone}
              </p>
              <p>
                {group.starts_on} - {group.ends_on}
              </p>
              <div className="button-row">
                <Link className="ghost-button" to={`/dashboard/groups/${group.id}`}>
                  Studentlar
                </Link>
                <button className="ghost-button" type="button" onClick={() => beginEdit(group)}>
                  Edit
                </button>
                <button className="danger-button" type="button" onClick={() => void deleteGroup(group.id)}>
                  Delete
                </button>
              </div>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}


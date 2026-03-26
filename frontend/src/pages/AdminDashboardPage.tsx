import axios from "axios";
import { startTransition, useDeferredValue, useEffect, useState } from "react";

import { api } from "../api/client";
import { CircularStat } from "../components/CircularStat";
import { MetricCard } from "../components/MetricCard";
import { useAuth } from "../contexts/AuthContext";
import type { AdminOverview, TestItem } from "../types";

export function AdminDashboardPage() {
  const { user, logout } = useAuth();
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [tests, setTests] = useState<TestItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  const deferredSearch = useDeferredValue(search);

  useEffect(() => {
    async function loadAdminWorkspace() {
      setIsLoading(true);
      setError("");
      try {
        const [overviewResponse, testsResponse] = await Promise.all([
          api.get<AdminOverview>("/admin/overview"),
          api.get<TestItem[]>("/tests"),
        ]);
        startTransition(() => {
          setOverview(overviewResponse.data);
          setTests(testsResponse.data);
        });
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Admin ma'lumotlarini yuklab bo'lmadi.");
        } else {
          setError("Admin ma'lumotlarini yuklab bo'lmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadAdminWorkspace();
  }, []);

  const filteredUsers =
    overview?.users.filter((entry) => {
      const query = deferredSearch.trim().toLowerCase();
      if (!query) {
        return true;
      }
      return (
        entry.name.toLowerCase().includes(query) ||
        entry.email.toLowerCase().includes(query) ||
        entry.role.toLowerCase().includes(query)
      );
    }) ?? [];

  const teacherShare =
    overview && overview.counts.users_count
      ? (overview.counts.teachers_count / overview.counts.users_count) * 100
      : 0;
  const adminShare =
    overview && overview.counts.users_count
      ? (overview.counts.admins_count / overview.counts.users_count) * 100
      : 0;
  const activeTests = tests.filter((test) => test.is_active).length;
  const activeTestRatio = tests.length ? (activeTests / tests.length) * 100 : 0;
  const groupedTestRatio =
    overview && overview.counts.tests_count
      ? (overview.counts.groups_count / overview.counts.tests_count) * 100
      : 0;

  return (
    <main className="workspace-shell">
      <section className="workspace-hero">
        <div>
          <span className="eyebrow">Admin Control Room</span>
          <h1>{user?.name} uchun boshqaruv paneli</h1>
          <p>Userlar, teacherlar, grouplar va umumiy test oqimi bitta control layerda.</p>
        </div>
        <button className="ghost-button" type="button" onClick={logout}>
          Chiqish
        </button>
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}
      {isLoading ? <section className="panel section-panel">Yuklanmoqda...</section> : null}

      {!isLoading && overview ? (
        <section className="workspace-stack">
          <section className="metric-grid">
            <MetricCard label="Users" value={String(overview.counts.users_count)} />
            <MetricCard label="Teachers" value={String(overview.counts.teachers_count)} />
            <MetricCard label="Admins" value={String(overview.counts.admins_count)} />
            <MetricCard label="Groups" value={String(overview.counts.groups_count)} />
            <MetricCard label="Tests" value={String(overview.counts.tests_count)} />
            <MetricCard label="Submissions" value={String(overview.counts.submissions_count)} />
          </section>

          <section className="orbit-grid">
            <CircularStat
              label="Teacher Share"
              value={teacherShare}
              caption="Barcha userlar ichida"
              tone="primary"
            />
            <CircularStat
              label="Admin Share"
              value={adminShare}
              caption="Barcha userlar ichida"
              tone="accent"
            />
            <CircularStat
              label="Active Test Ratio"
              value={activeTestRatio}
              caption="Hozir active bo'lgan testlar"
              tone="success"
            />
            <CircularStat
              label="Grouped Test Ratio"
              value={groupedTestRatio}
              caption="Group schedule bilan"
              tone="primary"
            />
          </section>

          <section className="dashboard-grid-v2">
            <article className="panel section-panel">
              <div className="section-header">
                <div>
                  <span className="eyebrow">Teachers</span>
                  <h2>Teacher kesimida samaradorlik</h2>
                </div>
              </div>
              <div className="card-grid dense-grid">
                {overview.teachers.map((teacher) => (
                  <article className="mini-card" key={teacher.teacher_id}>
                    <strong>{teacher.teacher_name}</strong>
                    <span>{teacher.email}</span>
                    <p>{teacher.tests_count} ta test</p>
                    <p>{teacher.submissions_count} ta topshirish</p>
                    <p>{teacher.average_score}% average</p>
                    <p>{teacher.pass_rate}% pass rate</p>
                  </article>
                ))}
              </div>
            </article>

            <article className="panel section-panel">
              <div className="section-header">
                <div>
                  <span className="eyebrow">Students</span>
                  <h2>Student activity</h2>
                </div>
              </div>
              <div className="card-grid dense-grid">
                {overview.students.map((student) => (
                  <article className="mini-card" key={student.student_name}>
                    <strong>{student.student_name}</strong>
                    <span>{student.attempts} ta urinish</span>
                    <p>{student.average_score}% average</p>
                    <p>
                      {student.most_recent_submission
                        ? new Date(student.most_recent_submission).toLocaleString()
                        : "No recent activity"}
                    </p>
                  </article>
                ))}
              </div>
            </article>
          </section>

          <section className="dashboard-grid-v2">
            <article className="panel section-panel">
              <div className="section-header">
                <div>
                  <span className="eyebrow">Users</span>
                  <h2>Autentifikatsiya userlari</h2>
                </div>
                <label className="field inline-field">
                  <span>Qidirish</span>
                  <input
                    type="search"
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Name, email yoki role"
                  />
                </label>
              </div>
              <div className="results-stack">
                {filteredUsers.map((entry) => (
                  <article className="result-card compact-card" key={entry.id}>
                    <strong>{entry.name}</strong>
                    <span>{entry.email}</span>
                    <p>Role: {entry.role}</p>
                    <p>Tests: {entry.tests_count}</p>
                    <p>Submissions: {entry.submissions_count}</p>
                    <p>Average: {entry.average_score}%</p>
                  </article>
                ))}
              </div>
            </article>

            <article className="panel section-panel">
              <div className="section-header">
                <div>
                  <span className="eyebrow">System Tests</span>
                  <h2>Barcha teacher testlari</h2>
                </div>
              </div>
              <div className="card-grid dense-grid">
                {tests.map((test) => (
                  <article className="test-card enriched-card" key={test.id}>
                    <div className="test-card__meta">
                      <span className={`status-pill ${test.is_active ? "status-pill--live" : ""}`}>
                        {test.is_active ? "Active" : "Scheduled"}
                      </span>
                      <span>{test.question_count} savol</span>
                    </div>
                    <strong>{test.title}</strong>
                    <p>{test.creator_name ?? "Unknown creator"}</p>
                    <p>{test.group_name ? `Group: ${test.group_name}` : "Group: no schedule"}</p>
                    <p>{test.result_count} topshirish</p>
                  </article>
                ))}
              </div>
            </article>
          </section>
        </section>
      ) : null}
    </main>
  );
}


import axios from "axios";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../../api/client";
import { CircularStat } from "../../components/CircularStat";
import { MetricCard } from "../../components/MetricCard";
import type { CodingStudentDashboard } from "../../types";

export function TeacherCodingStudentDashboardPage() {
  const { challengeId, studentName } = useParams();
  const [dashboard, setDashboard] = useState<CodingStudentDashboard | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDashboard() {
      if (!challengeId || !studentName) {
        setError("Coding student dashboard topilmadi.");
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      setError("");
      try {
        const response = await api.get<CodingStudentDashboard>(
          `/coding-challenges/${challengeId}/students/${encodeURIComponent(studentName)}/dashboard`,
        );
        setDashboard(response.data);
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Coding student dashboard yuklanmadi.");
        } else {
          setError("Coding student dashboard yuklanmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadDashboard();
  }, [challengeId, studentName]);

  if (isLoading) {
    return <section className="panel section-panel">Yuklanmoqda...</section>;
  }

  if (!dashboard) {
    return <section className="panel section-panel">{error || "Coding dashboard topilmadi."}</section>;
  }

  return (
    <section className="workspace-stack">
      <section className="page-header panel">
        <div className="page-header__copy">
          <span className="eyebrow">Coding Student Dashboard</span>
          <h1>{dashboard.student_name}</h1>
          <p>
            {dashboard.challenge_title} challenge’i bo‘yicha studentning coding urinishlari, violation va testcase
            kesimidagi natijalari.
          </p>
        </div>
      </section>

      <section className="metric-grid">
        <MetricCard label="Attempts" value={String(dashboard.attempts)} />
        <MetricCard label="Average Pass" value={`${dashboard.average_pass_rate}%`} />
        <MetricCard label="Best Pass" value={`${dashboard.best_pass_rate}%`} />
        <MetricCard label="Violations" value={String(dashboard.total_violations)} />
        <MetricCard label="Pass" value={String(dashboard.pass_count)} />
        <MetricCard label="Cheat" value={String(dashboard.cheat_count)} />
      </section>

      <section className="orbit-grid">
        <CircularStat label="Average Pass" value={dashboard.average_pass_rate} tone="success" />
        <CircularStat label="Best Attempt" value={dashboard.best_pass_rate} />
        <CircularStat label="Cheat Ratio" value={dashboard.attempts ? (dashboard.cheat_count / dashboard.attempts) * 100 : 0} tone="accent" />
      </section>

      <section className="dashboard-grid-v2">
        <article className="panel section-panel">
          <div className="section-header">
            <div>
              <span className="eyebrow">Case Performance</span>
              <h2>Testcase bo‘yicha ishlashi</h2>
            </div>
          </div>
          <div className="mini-card-grid">
            {dashboard.case_performance.map((item) => (
              <article className="mini-card" key={`${item.label}-${item.input}`}>
                <strong>{item.label}</strong>
                <span>{item.pass_rate}% pass rate</span>
                <p>{item.attempts} urinish</p>
                <p>{item.is_hidden ? "Hidden testcase" : "Visible testcase"}</p>
              </article>
            ))}
          </div>
        </article>

        <article className="panel section-panel">
          <div className="section-header">
            <div>
              <span className="eyebrow">Recent Submissions</span>
              <h2>Oxirgi urinishlar</h2>
            </div>
          </div>
          <div className="results-stack">
            {dashboard.recent_submissions.map((submission) => (
              <article className="result-card compact-card" key={submission.id}>
                <strong>
                  {submission.passed_count}/{submission.total_count} passed
                </strong>
                <span>Status: {submission.status}</span>
                <p>Violations: {submission.violations}</p>
                <p>{new Date(submission.submitted_at).toLocaleString()}</p>
              </article>
            ))}
          </div>
        </article>
      </section>
    </section>
  );
}

import axios from "axios";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import { CircularStat } from "../../components/CircularStat";
import { MetricCard } from "../../components/MetricCard";
import type { StudentDashboard } from "../../types";
import { api } from "../../api/client";

export function TeacherStudentDashboardPage() {
  const { groupId, studentName } = useParams();
  const [dashboard, setDashboard] = useState<StudentDashboard | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDashboard() {
      if (!groupId || !studentName) {
        setError("Student dashboard topilmadi.");
        setIsLoading(false);
        return;
      }
      setIsLoading(true);
      setError("");
      try {
        const response = await api.get<StudentDashboard>(
          `/results/student-dashboard?student_name=${encodeURIComponent(studentName)}&group_id=${groupId}`,
        );
        setDashboard(response.data);
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Student dashboard yuklanmadi.");
        } else {
          setError("Student dashboard yuklanmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadDashboard();
  }, [groupId, studentName]);

  if (isLoading) {
    return <section className="panel section-panel">Yuklanmoqda...</section>;
  }

  if (!dashboard) {
    return <section className="panel section-panel">{error || "Student dashboard topilmadi."}</section>;
  }

  const passRate = dashboard.attempts ? (dashboard.pass_count / dashboard.attempts) * 100 : 0;

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">Student Dashboard</span>
          <h1>{dashboard.student_name}</h1>
          <p>{dashboard.group_name ?? "Tanlanmagan group"} bo'yicha mavzu va natija ko'rsatkichlari.</p>
        </div>
      </section>

      <section className="metric-grid">
        <MetricCard label="Attempts" value={String(dashboard.attempts)} />
        <MetricCard label="Average" value={`${dashboard.average_score}%`} />
        <MetricCard label="Pass" value={String(dashboard.pass_count)} />
        <MetricCard label="Fail" value={String(dashboard.fail_count)} />
        <MetricCard label="Cheat" value={String(dashboard.cheat_count)} />
      </section>

      <section className="orbit-grid">
        <CircularStat label="Pass Rate" value={passRate} tone="success" />
        <CircularStat
          label="Best Topic"
          value={dashboard.topic_performance[0]?.success_rate ?? 0}
          caption={dashboard.topic_performance[0]?.topic ?? "N/A"}
        />
        <CircularStat
          label="Weakest Topic"
          value={dashboard.topic_performance[dashboard.topic_performance.length - 1]?.success_rate ?? 0}
          caption={dashboard.topic_performance[dashboard.topic_performance.length - 1]?.topic ?? "N/A"}
          tone="accent"
        />
      </section>

      <section className="dashboard-grid-v2">
        <article className="panel section-panel">
          <div className="section-header">
            <div>
              <span className="eyebrow">Topics</span>
              <h2>Mavzu kesimidagi ishlashi</h2>
            </div>
          </div>
          <div className="mini-card-grid">
            {dashboard.topic_performance.map((topic) => (
              <article className="mini-card" key={topic.topic}>
                <strong>{topic.topic}</strong>
                <span>{topic.success_rate}% success</span>
                <p>
                  {topic.correct}/{topic.attempts} to'g'ri
                </p>
              </article>
            ))}
          </div>
        </article>

        <article className="panel section-panel">
          <div className="section-header">
            <div>
              <span className="eyebrow">Recent Results</span>
              <h2>Oxirgi topshirilganlar</h2>
            </div>
          </div>
          <div className="results-stack">
            {dashboard.recent_results.map((result) => (
              <article className="result-card compact-card" key={result.id}>
                <strong>{result.test?.title ?? "Unknown test"}</strong>
                <span>{result.score}%</span>
                <p>Status: {result.status}</p>
                <p>{new Date(result.submitted_at).toLocaleString()}</p>
              </article>
            ))}
          </div>
        </article>
      </section>
    </section>
  );
}


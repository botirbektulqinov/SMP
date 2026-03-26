import { CircularStat } from "../../components/CircularStat";
import { MetricCard } from "../../components/MetricCard";
import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";

export function TeacherOverviewPage() {
  const { analytics, isLoading, error } = useTeacherWorkspace();

  if (isLoading) {
    return <section className="panel section-panel">Yuklanmoqda...</section>;
  }

  if (!analytics) {
    return <section className="panel section-panel">{error || "Analytics topilmadi."}</section>;
  }

  const activeTestRate = analytics.overview.tests_count
    ? (analytics.overview.active_tests_count / analytics.overview.tests_count) * 100
    : 0;

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">Overview</span>
          <h1>Teacher analytics</h1>
          <p>Mavzular, guruhlar va oxirgi natijalar kesimida umumiy ko'rinish.</p>
        </div>
      </section>

      <section className="metric-grid">
        <MetricCard label="Tests" value={String(analytics.overview.tests_count)} />
        <MetricCard label="Active" value={String(analytics.overview.active_tests_count)} />
        <MetricCard label="Submissions" value={String(analytics.overview.submissions_count)} />
        <MetricCard label="Avg score" value={`${analytics.overview.average_score}%`} />
        <MetricCard label="Pass rate" value={`${analytics.overview.pass_rate}%`} />
      </section>

      <section className="orbit-grid">
        <CircularStat label="Pass Rate" value={analytics.overview.pass_rate} tone="success" />
        <CircularStat label="Average Score" value={analytics.overview.average_score} tone="primary" />
        <CircularStat label="Active Test Ratio" value={activeTestRate} tone="accent" />
        <CircularStat
          label="Top Topic"
          value={analytics.topic_performance[0]?.success_rate ?? 0}
          caption={analytics.topic_performance[0]?.topic ?? "N/A"}
        />
      </section>

      <section className="dashboard-grid-v2">
        <article className="panel section-panel">
          <div className="section-header">
            <div>
              <span className="eyebrow">Topics</span>
              <h2>Mavzu natijalari</h2>
            </div>
          </div>
          <div className="mini-card-grid">
            {analytics.topic_performance.map((topic) => (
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
              <span className="eyebrow">Groups</span>
              <h2>Guruh natijalari</h2>
            </div>
          </div>
          <div className="card-grid dense-grid">
            {analytics.group_performance.map((group) => (
              <article className="mini-card" key={group.group_id}>
                <strong>{group.group_name}</strong>
                <span>{group.attempts} urinish</span>
                <p>Average: {group.average_score}%</p>
                <p>Pass rate: {group.pass_rate}%</p>
              </article>
            ))}
          </div>
        </article>
      </section>

      <section className="panel section-panel">
        <div className="section-header">
          <div>
            <span className="eyebrow">Recent Results</span>
            <h2>Oxirgi topshirilganlar</h2>
          </div>
        </div>
        <div className="card-grid">
          {analytics.recent_results.map((result) => (
            <article className="result-card enriched-card" key={result.id}>
              <strong>{result.student_name}</strong>
              <span>{result.test?.title ?? "Unknown test"}</span>
              <p>{result.score}% score</p>
              <p>Group: {result.student_group_name ?? "Tanlanmagan"}</p>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}


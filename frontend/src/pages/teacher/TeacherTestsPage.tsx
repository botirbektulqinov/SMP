import { Link } from "react-router-dom";

import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";

export function TeacherTestsPage() {
  const { tests, isLoading, error } = useTeacherWorkspace();
  const activeTests = tests.filter((test) => test.is_active).length;
  const scheduledTests = tests.length - activeTests;
  const totalSubmissions = tests.reduce((sum, test) => sum + test.result_count, 0);

  return (
    <section className="workspace-stack">
      <section className="page-header panel">
        <div className="page-header__copy">
          <span className="eyebrow">Tests</span>
          <h1>Testlar</h1>
          <p>Testlar alohida kartalarda, edit va public linklar esa toza action bloklarda turadi.</p>
        </div>
        <div className="page-header__actions">
          <Link className="primary-button" to="/dashboard/tests/new">
            Yangi test
          </Link>
        </div>
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}
      {isLoading ? <section className="panel section-panel">Yuklanmoqda...</section> : null}

      <section className="metric-grid">
        <article className="metric-card">
          <strong>{tests.length}</strong>
          <p>Jami test</p>
        </article>
        <article className="metric-card">
          <strong>{activeTests}</strong>
          <p>Hozir active</p>
        </article>
        <article className="metric-card">
          <strong>{scheduledTests}</strong>
          <p>Scheduled</p>
        </article>
        <article className="metric-card">
          <strong>{totalSubmissions}</strong>
          <p>Jami topshirish</p>
        </article>
      </section>

      <section className="panel section-panel">
        <div className="card-grid">
          {tests.map((test) => (
            <article className="test-card listing-card" key={test.id}>
              <div className="listing-card__meta">
                <span className={`status-pill ${test.is_active ? "status-pill--live" : ""}`}>
                  {test.is_active ? "Active" : "Scheduled"}
                </span>
                <span className="inline-pill">{test.question_count} savol</span>
              </div>
              <div className="listing-card__body">
                <h3>{test.title}</h3>
                <p>{test.group_name ? `Group: ${test.group_name}` : "Group: biriktirilmagan"}</p>
                <p>
                  {new Date(test.active_from).toLocaleString()} - {new Date(test.active_until).toLocaleString()}
                </p>
                <p>{test.result_count} ta topshirish</p>
              </div>
              <div className="listing-card__footer">
                <Link className="ghost-button" to={`/dashboard/tests/${test.id}/edit`}>
                  Edit
                </Link>
                <a className="ghost-button" href={`/test/${test.link_uuid}`} target="_blank" rel="noreferrer">
                  Open
                </a>
              </div>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}

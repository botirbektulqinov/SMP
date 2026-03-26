import { Link } from "react-router-dom";

import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";

export function TeacherCodingPage() {
  const { codingChallenges, isLoading, error } = useTeacherWorkspace();
  const activeChallenges = codingChallenges.filter((challenge) => challenge.is_active).length;
  const totalSubmissions = codingChallenges.reduce((sum, challenge) => sum + challenge.submissions_count, 0);
  const visibleCaseAverage = codingChallenges.length
    ? Math.round(
        codingChallenges.reduce(
          (sum, challenge) => sum + challenge.test_cases_json.filter((item) => !item.is_hidden).length,
          0,
        ) / codingChallenges.length,
      )
    : 0;

  return (
    <section className="workspace-stack">
      <section className="page-header panel">
        <div className="page-header__copy">
          <span className="eyebrow">Coding</span>
          <h1>Python coding challenge'lar</h1>
          <p>LeetCode uslubidagi challenge'lar, hidden testcase va public link oqimi bir joyda boshqariladi.</p>
        </div>
        <div className="page-header__actions">
          <Link className="primary-button" to="/dashboard/coding/new">
            Yangi challenge
          </Link>
        </div>
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}
      {isLoading ? <section className="panel section-panel">Yuklanmoqda...</section> : null}

      <section className="metric-grid">
        <article className="metric-card">
          <strong>{codingChallenges.length}</strong>
          <p>Jami challenge</p>
        </article>
        <article className="metric-card">
          <strong>{activeChallenges}</strong>
          <p>Active challenge</p>
        </article>
        <article className="metric-card">
          <strong>{totalSubmissions}</strong>
          <p>Jami submit</p>
        </article>
        <article className="metric-card">
          <strong>{visibleCaseAverage}</strong>
          <p>O‘rtacha visible case</p>
        </article>
      </section>

      <section className="panel section-panel">
        <div className="card-grid">
          {codingChallenges.map((challenge) => (
            <article className="test-card listing-card" key={challenge.id}>
              <div className="listing-card__meta">
                <span className={`status-pill ${challenge.is_active ? "status-pill--live" : ""}`}>
                  {challenge.is_active ? "Active" : "Scheduled"}
                </span>
                <span className="inline-pill">{challenge.submissions_count} submissions</span>
              </div>
              <div className="listing-card__body">
                <h3>{challenge.title}</h3>
                <p>{challenge.group_name ? `Group: ${challenge.group_name}` : "Group: biriktirilmagan"}</p>
                <p>{challenge.function_name}()</p>
                <p>
                  {challenge.test_cases_json.filter((item) => !item.is_hidden).length} visible /{" "}
                  {challenge.test_cases_json.length} total testcase
                </p>
              </div>
              <div className="listing-card__footer">
                <Link className="ghost-button" to={`/dashboard/coding/${challenge.id}/edit`}>
                  Edit
                </Link>
                <Link className="ghost-button" to={`/dashboard/coding/${challenge.id}/results`}>
                  Results
                </Link>
                <a className="ghost-button" href={`/coding/${challenge.link_uuid}`} target="_blank" rel="noreferrer">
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

import { useDeferredValue, useState } from "react";

import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";

export function TeacherResultsPage() {
  const { results, isLoading, error } = useTeacherWorkspace();
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);

  const filteredResults = results.filter((result) => {
    const query = deferredSearch.trim().toLowerCase();
    if (!query) {
      return true;
    }
    return (
      result.student_name.toLowerCase().includes(query) ||
      (result.test?.title ?? "").toLowerCase().includes(query) ||
      (result.student_group_name ?? "").toLowerCase().includes(query) ||
      result.status.toLowerCase().includes(query)
    );
  });

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">Results</span>
          <h1>Natijalar</h1>
          <p>Group va student kesimida barcha topshirilgan test natijalari.</p>
        </div>
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}

      <section className="panel section-panel">
        <div className="section-header">
          <div>
            <span className="eyebrow">Search</span>
            <h2>Natijalarni qidirish</h2>
          </div>
          <label className="field inline-field">
            <span>Qidirish</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Student, group yoki test"
            />
          </label>
        </div>
        {isLoading ? <p>Yuklanmoqda...</p> : null}
        <div className="card-grid">
          {filteredResults.map((result) => (
            <article className="result-card enriched-card" key={result.id}>
              <strong>{result.student_name}</strong>
              <span>{result.test?.title ?? "Unknown test"}</span>
              <p>Group: {result.student_group_name ?? "Tanlanmagan"}</p>
              <p>{result.score}% score</p>
              <p>{result.violations} violation</p>
              <p>Status: {result.status}</p>
              <p>{new Date(result.submitted_at).toLocaleString()}</p>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}


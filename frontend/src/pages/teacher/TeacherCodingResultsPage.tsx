import axios from "axios";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../../api/client";
import type { CodingChallenge, CodingStudentSummary, CodingSubmission } from "../../types";

export function TeacherCodingResultsPage() {
  const { challengeId } = useParams();
  const [challenge, setChallenge] = useState<CodingChallenge | null>(null);
  const [students, setStudents] = useState<CodingStudentSummary[]>([]);
  const [submissions, setSubmissions] = useState<CodingSubmission[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadChallengeResults() {
      if (!challengeId) {
        setError("Coding challenge topilmadi.");
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      setError("");
      try {
        const [challengeResponse, studentsResponse, submissionsResponse] = await Promise.all([
          api.get<CodingChallenge>(`/coding-challenges/${challengeId}`),
          api.get<CodingStudentSummary[]>(`/coding-challenges/${challengeId}/students`),
          api.get<CodingSubmission[]>(`/coding-challenges/${challengeId}/submissions`),
        ]);
        setChallenge(challengeResponse.data);
        setStudents(studentsResponse.data);
        setSubmissions(submissionsResponse.data);
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Coding resultlari yuklanmadi.");
        } else {
          setError("Coding resultlari yuklanmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadChallengeResults();
  }, [challengeId]);

  const cheatCount = useMemo(
    () => submissions.filter((submission) => submission.status === "cheat").length,
    [submissions],
  );

  return (
    <section className="workspace-stack">
      <section className="page-header panel">
        <div className="page-header__copy">
          <span className="eyebrow">Coding Results</span>
          <h1>{challenge?.title ?? "Challenge results"}</h1>
          <p>Kimlar topshirgani, nechta urinish bo‘lgani va har bir student dashboardiga o‘tish shu sahifada.</p>
        </div>
        {challenge ? (
          <div className="page-header__actions">
            <Link className="ghost-button" to={`/dashboard/coding/${challenge.id}/edit`}>
              Edit
            </Link>
            <a className="primary-button" href={`/coding/${challenge.link_uuid}`} target="_blank" rel="noreferrer">
              Open public link
            </a>
          </div>
        ) : null}
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}
      {isLoading ? <section className="panel section-panel">Yuklanmoqda...</section> : null}

      {challenge ? (
        <section className="metric-grid">
          <article className="metric-card">
            <strong>{students.length}</strong>
            <p>Unique student</p>
          </article>
          <article className="metric-card">
            <strong>{submissions.length}</strong>
            <p>Jami submission</p>
          </article>
          <article className="metric-card">
            <strong>{cheatCount}</strong>
            <p>Cheat holatlar</p>
          </article>
          <article className="metric-card">
            <strong>{challenge.test_cases_json.length}</strong>
            <p>Testcase soni</p>
          </article>
        </section>
      ) : null}

      <section className="panel section-panel">
        <div className="section-header">
          <div>
            <span className="eyebrow">Students</span>
            <h2>Topshirgan studentlar</h2>
          </div>
        </div>
        <div className="card-grid">
          {students.map((student) => (
            <article className="student-insight" key={student.student_name}>
              <strong>{student.student_name}</strong>
              <span>{student.student_group_name ?? "Tanlanmagan group"}</span>
              <p>{student.attempts} urinish</p>
              <p>Average pass rate: {student.average_pass_rate}%</p>
              <p>Total violations: {student.total_violations}</p>
              <p>Status: {student.latest_status}</p>
              <Link
                className="ghost-button"
                to={`/dashboard/coding/${challengeId}/students/${encodeURIComponent(student.student_name)}`}
              >
                Dashboard
              </Link>
            </article>
          ))}
        </div>
      </section>

      <section className="panel section-panel">
        <div className="section-header">
          <div>
            <span className="eyebrow">Submissions</span>
            <h2>Oxirgi coding urinishlari</h2>
          </div>
        </div>
        <div className="card-grid">
          {submissions.map((submission) => (
            <article className="result-card enriched-card" key={submission.id}>
              <strong>{submission.student_name}</strong>
              <span>{submission.student_group_name ?? "Tanlanmagan group"}</span>
              <p>
                {submission.passed_count}/{submission.total_count} passed
              </p>
              <p>{submission.violations} violation</p>
              <p>Status: {submission.status}</p>
              <p>{new Date(submission.submitted_at).toLocaleString()}</p>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}

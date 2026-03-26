import axios from "axios";
import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api/client";
import { handlePythonEditorKeyDown } from "../utils/codeEditor";
import type {
  CodingCaseResult,
  CodingExecution,
  CodingSubmission,
  GroupOption,
  PublicCodingChallenge,
} from "../types";

function summarizeCaseError(error: string | null | undefined) {
  if (!error) {
    return "";
  }
  return error.split("\n").find((line) => line.trim())?.trim() ?? error.trim();
}

function ResultList({
  title,
  subtitle,
  results,
  status,
}: {
  title: string;
  subtitle: string;
  results: CodingCaseResult[];
  status: string;
}) {
  return (
    <section className="panel section-panel">
      <div className="section-header">
        <div>
          <span className="eyebrow">{subtitle}</span>
          <h2>{title}</h2>
        </div>
        <span className={`status-pill ${status === "pass" ? "status-pill--live" : ""}`}>{status}</span>
      </div>

      <div className="coding-result-grid">
        {results.map((item, index) => (
          <article className="result-card compact-card" key={`${item.input}-${index}`}>
            <strong>{item.passed ? "Passed" : "Failed"}</strong>
            <p>Input: {item.input}</p>
            <p>Expected: {item.expected_output}</p>
            <p>Actual: {item.actual_output ?? "None"}</p>
            {item.error ? <p>Error: {summarizeCaseError(item.error)}</p> : null}
            {item.is_hidden ? <span className="inline-pill inline-pill--muted">Hidden</span> : null}
          </article>
        ))}
      </div>
    </section>
  );
}

export function StudentCodingPage() {
  const { linkUuid } = useParams();
  const [challenge, setChallenge] = useState<PublicCodingChallenge | null>(null);
  const [studentName, setStudentName] = useState("");
  const [studentGroupId, setStudentGroupId] = useState("");
  const [code, setCode] = useState("");
  const [timeLeft, setTimeLeft] = useState(0);
  const [violations, setViolations] = useState(0);
  const [warning, setWarning] = useState("");
  const [error, setError] = useState("");
  const [runResult, setRunResult] = useState<CodingExecution | null>(null);
  const [submission, setSubmission] = useState<CodingSubmission | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [hasStarted, setHasStarted] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const studentNameRef = useRef("");
  const studentGroupIdRef = useRef("");
  const codeRef = useRef("");
  const violationsRef = useRef(0);
  const hasStartedRef = useRef(false);
  const isSubmittingRef = useRef(false);
  const isCompletedRef = useRef(false);
  const lastViolationAtRef = useRef(0);

  useEffect(() => {
    studentNameRef.current = studentName;
  }, [studentName]);

  useEffect(() => {
    studentGroupIdRef.current = studentGroupId;
  }, [studentGroupId]);

  useEffect(() => {
    codeRef.current = code;
  }, [code]);

  useEffect(() => {
    violationsRef.current = violations;
  }, [violations]);

  useEffect(() => {
    hasStartedRef.current = hasStarted;
  }, [hasStarted]);

  useEffect(() => {
    async function loadChallenge() {
      if (!linkUuid) {
        setError("Coding challenge link topilmadi.");
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      setError("");
      try {
        const response = await api.get<PublicCodingChallenge>(`/coding/${linkUuid}`);
        setChallenge(response.data);
        setCode(response.data.starter_code);
        codeRef.current = response.data.starter_code;
        setTimeLeft(response.data.duration_minutes * 60);
        if (response.data.available_groups.length === 1) {
          const nextGroupId = String(response.data.available_groups[0].id);
          setStudentGroupId(nextGroupId);
          studentGroupIdRef.current = nextGroupId;
        }
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Coding challenge yuklanmadi.");
        } else {
          setError("Coding challenge yuklanmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadChallenge();
  }, [linkUuid]);

  const hasVisibleCases = useMemo(
    () => Boolean(challenge?.visible_test_cases?.length),
    [challenge?.visible_test_cases],
  );

  function buildPayload(forcedViolations?: number) {
    return {
      student_name: studentNameRef.current.trim(),
      student_group_id: studentGroupIdRef.current ? Number(studentGroupIdRef.current) : null,
      code: codeRef.current,
      violations: forcedViolations ?? violationsRef.current,
    };
  }

  function validateSession() {
    if (!challenge) {
      return false;
    }
    if (!studentNameRef.current.trim()) {
      setError("Ism-familyani kiriting.");
      return false;
    }
    if (challenge.available_groups.length > 0 && !studentGroupIdRef.current) {
      setError("Guruhni tanlang.");
      return false;
    }
    if (!codeRef.current.trim()) {
      setError("Code yozilishi kerak.");
      return false;
    }
    return true;
  }

  async function requestCodingFullscreen() {
    if (!document.fullscreenElement) {
      try {
        await document.documentElement.requestFullscreen();
      } catch {
        setWarning("Fullscreen ruxsati berilmadi. Browserdan ruxsat bering.");
      }
    }
  }

  async function submitChallenge(reason?: string, forcedViolations?: number) {
    if (!challenge || isSubmittingRef.current || isCompletedRef.current) {
      return;
    }
    if (!validateSession()) {
      return;
    }

    isSubmittingRef.current = true;
    setIsSubmitting(true);
    setError("");

    try {
      const response = await api.post<CodingSubmission>(`/coding/submit/${challenge.id}`, buildPayload(forcedViolations));
      isCompletedRef.current = true;
      setSubmission(response.data);
      setHasStarted(false);
      if (reason) {
        setWarning(reason);
      }
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      }
    } catch (submitError) {
      if (axios.isAxiosError(submitError)) {
        setError(submitError.response?.data?.detail ?? "Challenge yuborilmadi.");
      } else {
        setError("Challenge yuborilmadi.");
      }
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  async function registerViolation(reason: string) {
    if (!challenge || !hasStartedRef.current || isCompletedRef.current || isSubmittingRef.current) {
      return;
    }

    const now = Date.now();
    if (now - lastViolationAtRef.current < 900) {
      return;
    }
    lastViolationAtRef.current = now;

    const nextViolations = violationsRef.current + 1;
    violationsRef.current = nextViolations;
    setViolations(nextViolations);

    if (nextViolations > challenge.max_allowed_violations) {
      await submitChallenge(
        `Cheklov buzilishi ko'paydi. Oxirgi holat: ${reason}. Coding session avtomatik yopildi.`,
        nextViolations,
      );
      return;
    }

    setWarning(
      `${reason}. Ogohlantirish ${nextViolations}/${challenge.max_allowed_violations}. Yana takrorlansa session yopiladi.`,
    );

    if (!document.fullscreenElement) {
      await requestCodingFullscreen();
    }
  }

  async function startChallenge() {
    if (!validateSession() || !challenge) {
      return;
    }

    setError("");
    setWarning("Monitoring yoqildi. Fullscreen, aktiv tab va copy/paste cheklovi ishlaydi.");
    setHasStarted(true);
    hasStartedRef.current = true;
    setTimeLeft(challenge.duration_minutes * 60);
    setViolations(0);
    violationsRef.current = 0;
    setRunResult(null);
    setSubmission(null);
    isCompletedRef.current = false;
    await requestCodingFullscreen();
  }

  async function handleRun() {
    if (!challenge || !hasStarted || !validateSession()) {
      return;
    }

    setIsRunning(true);
    setError("");
    try {
      const response = await api.post<CodingExecution>(`/coding/run/${challenge.id}`, buildPayload());
      setRunResult(response.data);
    } catch (runError) {
      if (axios.isAxiosError(runError)) {
        setError(runError.response?.data?.detail ?? "Run bajarilmadi.");
      } else {
        setError("Run bajarilmadi.");
      }
    } finally {
      setIsRunning(false);
    }
  }

  useEffect(() => {
    if (!hasStarted || submission) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      setTimeLeft((current) => {
        if (current <= 1) {
          window.clearInterval(timer);
          void submitChallenge("Vaqt tugadi. Coding challenge avtomatik yuborildi.");
          return 0;
        }
        return current - 1;
      });
    }, 1000);

    return () => window.clearInterval(timer);
  }, [hasStarted, submission]);

  useEffect(() => {
    if (!hasStarted || submission) {
      return undefined;
    }

    const handleFullscreenChange = () => {
      if (!document.fullscreenElement) {
        void registerViolation("Fullscreen tark etildi");
      }
    };

    const handleVisibilityChange = () => {
      if (document.hidden) {
        void registerViolation("Tab almashtirildi yoki fokus yo'qoldi");
      }
    };

    const handleWindowBlur = () => {
      void registerViolation("Window focus yo'qoldi");
    };

    const preventAction = (event: Event) => event.preventDefault();

    document.addEventListener("fullscreenchange", handleFullscreenChange);
    document.addEventListener("visibilitychange", handleVisibilityChange);
    window.addEventListener("blur", handleWindowBlur);
    document.addEventListener("contextmenu", preventAction);
    document.addEventListener("copy", preventAction);
    document.addEventListener("cut", preventAction);
    document.addEventListener("paste", preventAction);

    return () => {
      document.removeEventListener("fullscreenchange", handleFullscreenChange);
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      window.removeEventListener("blur", handleWindowBlur);
      document.removeEventListener("contextmenu", preventAction);
      document.removeEventListener("copy", preventAction);
      document.removeEventListener("cut", preventAction);
      document.removeEventListener("paste", preventAction);
    };
  }, [hasStarted, submission, challenge]);

  function formatTime(seconds: number) {
    const minutes = Math.floor(seconds / 60)
      .toString()
      .padStart(2, "0");
    const remainingSeconds = (seconds % 60).toString().padStart(2, "0");
    return `${minutes}:${remainingSeconds}`;
  }

  if (isLoading) {
    return <main className="student-shell">Coding challenge yuklanmoqda...</main>;
  }

  if (!challenge) {
    return (
      <main className="student-shell">
        <section className="panel student-panel">{error || "Challenge topilmadi."}</section>
      </main>
    );
  }

  return (
    <main className="student-exam-shell">
      <section className="exam-app">
        <header className="panel exam-topbar coding-topbar">
          <div className="exam-topbar__title">
            <span className="eyebrow">Python Coding</span>
            <h1>{challenge.title}</h1>
            <p className="inline-note">{challenge.description}</p>
          </div>
          <div className="exam-topbar__stats">
            <article className="exam-stat">
              <span>Timer</span>
              <strong>{formatTime(timeLeft)}</strong>
            </article>
            <article className="exam-stat">
              <span>Visible Cases</span>
              <strong>{challenge.visible_test_cases.length}</strong>
            </article>
            <article className="exam-stat">
              <span>Violations</span>
              <strong>{violations}</strong>
            </article>
          </div>
        </header>

        <section className="coding-grid coding-grid--modern">
          <aside className="panel coding-problem-card">
            <div className="field-stack">
              <span className="eyebrow">Monitoring</span>
              <h2>Coding session nazorati</h2>
              <p className="inline-note">
                Fullscreen, tab yoki focus cheklovi {challenge.max_allowed_violations} martadan oshsa submission
                avtomatik <strong>cheat</strong> bo'ladi.
              </p>
            </div>

            {!hasStarted && !submission ? (
              <div className="field-stack">
                <label className="field">
                  <span>Ism-familya</span>
                  <input value={studentName} onChange={(event) => setStudentName(event.target.value)} />
                </label>

                {challenge.available_groups.length > 0 ? (
                  <label className="field">
                    <span>Group</span>
                    <select value={studentGroupId} onChange={(event) => setStudentGroupId(event.target.value)}>
                      <option value="">Group tanlang</option>
                      {challenge.available_groups.map((group: GroupOption) => (
                        <option key={group.id} value={group.id}>
                          {group.name}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : null}

                <button className="primary-button" type="button" onClick={() => void startChallenge()}>
                  Codingni boshlash
                </button>
              </div>
            ) : null}

            {hasStarted ? (
              <div className="code-actions">
                <button
                  className="ghost-button"
                  type="button"
                  onClick={() => void handleRun()}
                  disabled={isRunning || isSubmitting || !hasVisibleCases}
                >
                  {isRunning ? "Run..." : "Run"}
                </button>
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => void submitChallenge("Challenge yuborildi.")}
                  disabled={isRunning || isSubmitting}
                >
                  {isSubmitting ? "Submitting..." : "Submit"}
                </button>
              </div>
            ) : null}

            {warning ? <p className="banner banner--warning">{warning}</p> : null}
            {error ? <p className="banner banner--error">{error}</p> : null}

            {submission ? (
              <section className="result-card">
                <span className="eyebrow">Submission Complete</span>
                <h3>Status: {submission.status}</h3>
                <p>
                  Passed: {submission.passed_count}/{submission.total_count}
                </p>
                <p>Violations: {submission.violations}</p>
              </section>
            ) : null}

            <article className="judge-note">
              <span className="eyebrow">Judge format</span>
              <h3>Input bitta list sifatida uzatiladi</h3>
              <p className="muted-copy">
                Agar testcase inputi <code>[1,2,3,4]</code> bo'lsa, judge funksiyani{" "}
                <code>{challenge.function_name}([1,2,3,4])</code> ko'rinishida chaqiradi.
              </p>
              <pre className="helper-code">
{`def ${challenge.function_name}(nums):
    # nums -> single list argument
    return ...

${challenge.function_name}([1, 2, 3, 4])`}
              </pre>
              <p className="muted-copy">
                Bir nechta argument kerak bo'lsa testcase inputini{" "}
                <code>{'{"args":[2,3],"kwargs":{}}'}</code> formatida yozing.
              </p>
            </article>

            <div className="field-stack">
              <div>
                <span className="eyebrow">Visible Testcases</span>
                <h3>Run shu case'larda ishlaydi</h3>
              </div>
              <div className="mini-card-grid">
                {challenge.visible_test_cases.map((testCase, index) => (
                  <article className="mini-card" key={`${testCase.input}-${index}`}>
                    <strong>Case {index + 1}</strong>
                    <p>Input: {testCase.input}</p>
                    <p>Expected: {testCase.expected_output}</p>
                  </article>
                ))}
              </div>
            </div>
          </aside>

          <section className="exam-content-area">
            {hasStarted ? (
              <section className="panel coding-editor-card">
                <div className="code-toolbar">
                  <div>
                    <span className="eyebrow">Editor</span>
                    <h2>Python workspace</h2>
                    <p className="muted-copy">
                      Run visible testcase'larda tekshiradi, Submit esa barcha hidden case'larni ham baholaydi.
                    </p>
                  </div>
                </div>

                <label className="field">
                  <span>Code</span>
                  <textarea
                    rows={24}
                    className="code-area code-area--large"
                    value={code}
                    onChange={(event) => {
                      setCode(event.target.value);
                      setRunResult(null);
                    }}
                    onKeyDown={(event) =>
                      handlePythonEditorKeyDown(event, (nextValue) => {
                        setCode(nextValue);
                        setRunResult(null);
                      })
                    }
                    spellCheck={false}
                  />
                </label>
              </section>
            ) : (
              <section className="panel exam-brief-modern">
                <span className="eyebrow">Coding Brief</span>
                <h2>Challenge boshlanishidan oldin</h2>
                <p>
                  Browser-level monitoring ishlaydi: fullscreen, tab switch, focus loss va copy/paste restriction.
                  Challenge boshlangandan keyin shu oynada qoling.
                </p>
              </section>
            )}

            {runResult ? (
              <ResultList
                title={`${runResult.passed_count}/${runResult.total_count} visible testcase passed`}
                subtitle="Run result"
                results={runResult.results_json}
                status={runResult.status}
              />
            ) : null}

            {submission ? (
              <ResultList
                title={`${submission.passed_count}/${submission.total_count} total testcase passed`}
                subtitle="Submit result"
                results={submission.results_json}
                status={submission.status}
              />
            ) : null}
          </section>
        </section>
      </section>
    </main>
  );
}

import axios from "axios";
import { memo, useEffect, useMemo, useRef, useState, type Dispatch, type SetStateAction } from "react";
import { useParams } from "react-router-dom";

import { api } from "../api/client";
import type { PublicQuestion, PublicTest } from "../types";

interface SubmissionResult {
  id: number;
  score: number;
  status: string;
  violations: number;
}

interface ExamQuestionsListProps {
  questions: PublicQuestion[];
  answers: Array<number | null>;
  setAnswers: Dispatch<SetStateAction<Array<number | null>>>;
}

const ExamQuestionsList = memo(function ExamQuestionsList({
  questions,
  answers,
  setAnswers,
}: ExamQuestionsListProps) {
  function selectAnswer(questionIndex: number, answerIndex: number) {
    setAnswers((current) =>
      current.map((answer, currentIndex) => (currentIndex === questionIndex ? answerIndex : answer)),
    );
  }

  return (
    <div className="exam-questions-stack">
      {questions.map((question, questionIndex) => (
        <article className="panel exam-question-card" key={`${question.question}-${questionIndex}`}>
          <div className="exam-question__head">
            <span className="status-pill">{question.topic}</span>
            <strong>{questionIndex + 1}-savol</strong>
          </div>
          <h2>{question.question}</h2>
          {question.image_data ? (
            <div className="question-media">
              <img src={question.image_data} alt={`Question ${questionIndex + 1}`} />
            </div>
          ) : null}
          {question.explanation ? <p className="muted-copy">{question.explanation}</p> : null}
          <div className="field-stack">
            {question.options.map((option, optionIndex) => (
              <label className="option-choice" key={`${questionIndex}-${optionIndex}`}>
                <input
                  type="radio"
                  name={`question-${questionIndex}`}
                  checked={answers[questionIndex] === optionIndex}
                  onChange={() => selectAnswer(questionIndex, optionIndex)}
                />
                <span>{option}</span>
              </label>
            ))}
          </div>
        </article>
      ))}
    </div>
  );
});

export function StudentExamPage() {
  const { linkUuid } = useParams();
  const [test, setTest] = useState<PublicTest | null>(null);
  const [studentName, setStudentName] = useState("");
  const [studentGroupId, setStudentGroupId] = useState("");
  const [answers, setAnswers] = useState<Array<number | null>>([]);
  const [timeLeft, setTimeLeft] = useState(0);
  const [violations, setViolations] = useState(0);
  const [warning, setWarning] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [hasStarted, setHasStarted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [result, setResult] = useState<SubmissionResult | null>(null);

  const answersRef = useRef<Array<number | null>>([]);
  const violationsRef = useRef(0);
  const studentNameRef = useRef("");
  const hasStartedRef = useRef(false);
  const isSubmittingRef = useRef(false);
  const isCompletedRef = useRef(false);
  const lastViolationAtRef = useRef(0);

  useEffect(() => {
    studentNameRef.current = studentName;
  }, [studentName]);

  useEffect(() => {
    answersRef.current = answers;
  }, [answers]);

  useEffect(() => {
    violationsRef.current = violations;
  }, [violations]);

  useEffect(() => {
    hasStartedRef.current = hasStarted;
  }, [hasStarted]);

  useEffect(() => {
    async function loadTest() {
      if (!linkUuid) {
        setError("Test link topilmadi.");
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      setError("");
      try {
        const response = await api.get<PublicTest>(`/test/${linkUuid}`);
        const initialAnswers = Array.from({ length: response.data.questions_json.length }, () => null);
        setTest(response.data);
        if ((response.data.available_groups?.length ?? 0) === 1) {
          setStudentGroupId(String(response.data.available_groups?.[0].id ?? ""));
        }
        setAnswers(initialAnswers);
        answersRef.current = initialAnswers;
        setTimeLeft(response.data.duration_minutes * 60);
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Testni yuklab bo'lmadi.");
        } else {
          setError("Testni yuklab bo'lmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadTest();
  }, [linkUuid]);

  const questionCount = test?.questions_json.length ?? 0;
  const answeredCount = useMemo(() => answers.filter((answer) => answer !== null).length, [answers]);
  const answeredPercent = questionCount ? Math.round((answeredCount / questionCount) * 100) : 0;

  async function requestExamFullscreen() {
    if (!document.fullscreenElement) {
      try {
        await document.documentElement.requestFullscreen();
      } catch {
        setWarning("Fullscreen ruxsati berilmadi. Browserdan ruxsat bering.");
      }
    }
  }

  async function submitExam(reason?: string, forcedViolations?: number) {
    if (!test || isSubmittingRef.current || isCompletedRef.current) {
      return;
    }

    isSubmittingRef.current = true;
    setIsSubmitting(true);
    setError("");

    try {
      const response = await api.post<SubmissionResult>(`/submit/${test.id}`, {
        student_name: studentNameRef.current,
        student_group_id: studentGroupId ? Number(studentGroupId) : null,
        answers: answersRef.current,
        violations: forcedViolations ?? violationsRef.current,
      });
      isCompletedRef.current = true;
      setResult(response.data);
      setHasStarted(false);
      if (reason) {
        setWarning(reason);
      }
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      }
    } catch (submissionError) {
      if (axios.isAxiosError(submissionError)) {
        setError(submissionError.response?.data?.detail ?? "Natijani yuborib bo'lmadi.");
      } else {
        setError("Natijani yuborib bo'lmadi.");
      }
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  async function registerViolation(reason: string) {
    if (!test || !hasStartedRef.current || isCompletedRef.current || isSubmittingRef.current) {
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

    if (nextViolations > test.max_allowed_violations) {
      await submitExam(
        `Cheklov buzilishi ko'paydi. Oxirgi holat: ${reason}. Test avtomatik yopildi.`,
        nextViolations,
      );
      return;
    }

    setWarning(
      `${reason}. Ogohlantirish ${nextViolations}/${test.max_allowed_violations}. Yana takrorlansa test yopiladi.`,
    );

    if (!document.fullscreenElement) {
      await requestExamFullscreen();
    }
  }

  async function startExam() {
    if (!studentName.trim()) {
      setError("Ism-familyani kiriting.");
      return;
    }
    if ((test?.available_groups?.length ?? 0) > 0 && !studentGroupId) {
      setError("Guruhni tanlang.");
      return;
    }
    if (!test) {
      return;
    }

    setError("");
    setWarning("Monitoring yoqildi. Fullscreen va aktiv tab holatida ishlang.");
    setHasStarted(true);
    hasStartedRef.current = true;
    setTimeLeft(test.duration_minutes * 60);
    await requestExamFullscreen();
  }

  useEffect(() => {
    if (!hasStarted || result) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      setTimeLeft((current) => {
        if (current <= 1) {
          window.clearInterval(timer);
          void submitExam("Vaqt tugadi. Test avtomatik yuborildi.");
          return 0;
        }
        return current - 1;
      });
    }, 1000);

    return () => window.clearInterval(timer);
  }, [hasStarted, result]);

  useEffect(() => {
    if (!hasStarted || result) {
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
  }, [hasStarted, result, test]);

  function formatTime(seconds: number) {
    const minutes = Math.floor(seconds / 60)
      .toString()
      .padStart(2, "0");
    const remainingSeconds = (seconds % 60).toString().padStart(2, "0");
    return `${minutes}:${remainingSeconds}`;
  }

  if (isLoading) {
    return <main className="student-shell">Assessment yuklanmoqda...</main>;
  }

  if (error && !test) {
    return (
      <main className="student-shell">
        <section className="panel student-panel">
          <p className="banner banner--error">{error}</p>
        </section>
      </main>
    );
  }

  return (
    <main className="student-exam-shell">
      <section className="exam-app">
        <header className="panel exam-topbar">
          <div className="exam-topbar__title">
            <span className="eyebrow">Secure Session</span>
            <h1>{test?.title}</h1>
            {test?.group_name ? (
              <p className="inline-note">
                Group: {test.group_name} ({test.group_timezone ?? "UTC"})
              </p>
            ) : null}
          </div>
          <div className="exam-topbar__stats">
            <article className="exam-stat">
              <span>Timer</span>
              <strong>{formatTime(timeLeft)}</strong>
            </article>
            <article className="exam-stat">
              <span>Answered</span>
              <strong>
                {answeredCount}/{questionCount}
              </strong>
            </article>
            <article className="exam-stat">
              <span>Violations</span>
              <strong>{violations}</strong>
            </article>
          </div>
        </header>

        <section className="exam-grid-modern">
          <aside className="panel exam-control-card">
            <div className="field-stack">
              <span className="eyebrow">Monitoring</span>
              <h2>Test nazorati</h2>
              <p className="inline-note">
                Fullscreen, tab yoki focus cheklovi {test?.max_allowed_violations} martadan oshsa test
                avtomatik fail bo'ladi.
              </p>
            </div>

            <div className="exam-progress" aria-label="Javob berish progressi">
              <span style={{ width: `${answeredPercent}%` }} />
            </div>

            {!hasStarted && !result ? (
              <div className="field-stack">
                <label className="field">
                  <span>Ism-familya</span>
                  <input
                    type="text"
                    value={studentName}
                    onChange={(event) => setStudentName(event.target.value)}
                    placeholder="Ali Valiyev"
                  />
                </label>
                {(test?.available_groups?.length ?? 0) > 0 ? (
                  <label className="field">
                    <span>Guruh</span>
                    <select value={studentGroupId} onChange={(event) => setStudentGroupId(event.target.value)}>
                      <option value="">Guruhni tanlang</option>
                      {test?.available_groups?.map((group) => (
                        <option key={group.id} value={group.id}>
                          {group.name}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : null}
                <div className="exam-control-actions">
                  <button className="primary-button" type="button" onClick={() => void startExam()}>
                    Testni boshlash
                  </button>
                </div>
              </div>
            ) : null}

            {hasStarted ? (
              <div className="exam-control-actions">
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => void submitExam("Test yuborildi.")}
                  disabled={isSubmitting}
                >
                  {isSubmitting ? "Yuborilmoqda..." : "Testni yuborish"}
                </button>
              </div>
            ) : null}

            {warning ? <p className="banner banner--warning">{warning}</p> : null}
            {error && test ? <p className="banner banner--error">{error}</p> : null}

            {result ? (
              <section className="result-card">
                <span className="eyebrow">Submission Complete</span>
                <h3>Status: {result.status}</h3>
                <p>Score: {result.score}%</p>
                <p>Violations: {result.violations}</p>
              </section>
            ) : null}
          </aside>

          <section className="exam-content-area">
            {hasStarted && test ? (
              <ExamQuestionsList questions={test.questions_json} answers={answers} setAnswers={setAnswers} />
            ) : (
              <section className="panel exam-brief-modern">
                <span className="eyebrow">Exam Brief</span>
                <h2>Test boshlanishidan oldin</h2>
                <p>
                  Webcam va AI monitoring keyinroq qo'shilishi mumkin. Hozircha browser-level
                  monitoring ishlaydi: fullscreen, tab switch va focus loss.
                </p>
              </section>
            )}
          </section>
        </section>
      </section>
    </main>
  );
}

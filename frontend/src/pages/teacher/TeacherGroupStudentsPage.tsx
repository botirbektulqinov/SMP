import axios from "axios";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../../api/client";
import { useTeacherWorkspace } from "../../contexts/TeacherWorkspaceContext";
import type { GroupStudent } from "../../types";

export function TeacherGroupStudentsPage() {
  const { groupId } = useParams();
  const { groups } = useTeacherWorkspace();
  const [students, setStudents] = useState<GroupStudent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadStudents() {
      if (!groupId) {
        setError("Group topilmadi.");
        setIsLoading(false);
        return;
      }
      setIsLoading(true);
      setError("");
      try {
        const response = await api.get<GroupStudent[]>(`/results/groups/${groupId}/students`);
        setStudents(response.data);
      } catch (loadError) {
        if (axios.isAxiosError(loadError)) {
          setError(loadError.response?.data?.detail ?? "Studentlarni yuklab bo'lmadi.");
        } else {
          setError("Studentlarni yuklab bo'lmadi.");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadStudents();
  }, [groupId]);

  const group = groups.find((item) => String(item.id) === groupId);

  return (
    <section className="workspace-stack">
      <section className="workspace-hero teacher-content-hero">
        <div>
          <span className="eyebrow">Group Students</span>
          <h1>{group?.name ?? "Group"} ichidagi studentlar</h1>
          <p>Har bir student uchun alohida dashboardga o'tish mumkin.</p>
        </div>
      </section>

      {error ? <p className="banner banner--error">{error}</p> : null}

      <section className="panel section-panel">
        <div className="section-header">
          <div>
            <span className="eyebrow">Students</span>
            <h2>Guruh studentlari</h2>
          </div>
        </div>
        {isLoading ? <p>Yuklanmoqda...</p> : null}
        <div className="card-grid">
          {students.map((student) => (
            <article className="student-insight" key={student.student_name}>
              <strong>{student.student_name}</strong>
              <span>{student.attempts} urinish</span>
              <p>Average: {student.average_score}%</p>
              <p>Pass: {student.pass_count}</p>
              <p>Fail: {student.fail_count}</p>
              <p>Cheat: {student.cheat_count}</p>
              <Link
                className="ghost-button"
                to={`/dashboard/groups/${groupId}/students/${encodeURIComponent(student.student_name)}`}
              >
                Dashboard
              </Link>
            </article>
          ))}
        </div>
      </section>
    </section>
  );
}


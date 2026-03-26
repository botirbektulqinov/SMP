import { NavLink, Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext";
import { TeacherWorkspaceProvider } from "../contexts/TeacherWorkspaceContext";
import { TeacherCodingBuilderPage } from "../pages/teacher/TeacherCodingBuilderPage";
import { TeacherCodingPage } from "../pages/teacher/TeacherCodingPage";
import { TeacherCodingResultsPage } from "../pages/teacher/TeacherCodingResultsPage";
import { TeacherCodingStudentDashboardPage } from "../pages/teacher/TeacherCodingStudentDashboardPage";
import { TeacherGroupStudentsPage } from "../pages/teacher/TeacherGroupStudentsPage";
import { TeacherGroupsPage } from "../pages/teacher/TeacherGroupsPage";
import { TeacherOverviewPage } from "../pages/teacher/TeacherOverviewPage";
import { TeacherResultsPage } from "../pages/teacher/TeacherResultsPage";
import { TeacherStudentDashboardPage } from "../pages/teacher/TeacherStudentDashboardPage";
import { TeacherTestBuilderPage } from "../pages/teacher/TeacherTestBuilderPage";
import { TeacherTestsPage } from "../pages/teacher/TeacherTestsPage";

const NAV_ITEMS = [
  { to: "/dashboard/overview", label: "Overview" },
  { to: "/dashboard/groups", label: "Groups" },
  { to: "/dashboard/tests", label: "Tests" },
  { to: "/dashboard/results", label: "Results" },
  { to: "/dashboard/coding", label: "Coding" },
];

export function TeacherShell() {
  const { user, logout } = useAuth();

  return (
    <TeacherWorkspaceProvider>
      <main className="teacher-shell">
        <aside className="panel teacher-sidebar">
          <div className="teacher-sidebar__brand">
            <span className="eyebrow">Teacher Space</span>
            <h1>{user?.name}</h1>
            <p>Groups, tests, students va coding challenge'lar alohida sahifalarda.</p>
          </div>

          <nav className="teacher-nav" aria-label="Teacher navigation">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                className={({ isActive }) => `teacher-nav__link ${isActive ? "teacher-nav__link--active" : ""}`}
                to={item.to}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <button className="ghost-button" type="button" onClick={logout}>
            Chiqish
          </button>
        </aside>

        <section className="teacher-content">
          <Routes>
            <Route path="" element={<Navigate to="/dashboard/overview" replace />} />
            <Route path="overview" element={<TeacherOverviewPage />} />
            <Route path="groups" element={<TeacherGroupsPage />} />
            <Route path="groups/:groupId" element={<TeacherGroupStudentsPage />} />
            <Route path="groups/:groupId/students/:studentName" element={<TeacherStudentDashboardPage />} />
            <Route path="tests" element={<TeacherTestsPage />} />
            <Route path="tests/new" element={<TeacherTestBuilderPage />} />
            <Route path="tests/:testId/edit" element={<TeacherTestBuilderPage />} />
            <Route path="results" element={<TeacherResultsPage />} />
            <Route path="coding" element={<TeacherCodingPage />} />
            <Route path="coding/new" element={<TeacherCodingBuilderPage />} />
            <Route path="coding/:challengeId/edit" element={<TeacherCodingBuilderPage />} />
            <Route path="coding/:challengeId/results" element={<TeacherCodingResultsPage />} />
            <Route
              path="coding/:challengeId/students/:studentName"
              element={<TeacherCodingStudentDashboardPage />}
            />
          </Routes>
        </section>
      </main>
    </TeacherWorkspaceProvider>
  );
}

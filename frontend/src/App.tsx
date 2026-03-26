import { Navigate, Route, Routes, useLocation } from "react-router-dom";

import { ProtectedRoute } from "./components/ProtectedRoute";
import { ThemeToggle } from "./components/ThemeToggle";
import { DashboardPage } from "./pages/DashboardPage";
import { LoginPage } from "./pages/LoginPage";
import { StudentCodingPage } from "./pages/StudentCodingPage";
import { RegisterPage } from "./pages/RegisterPage";
import { StudentExamPage } from "./pages/StudentExamPage";

export default function App() {
  const location = useLocation();
  const isExamRoute =
    location.pathname.startsWith("/test/") || location.pathname.startsWith("/coding/");

  return (
    <>
      {!isExamRoute ? <ThemeToggle /> : null}
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/test/:linkUuid" element={<StudentExamPage />} />
        <Route path="/coding/:linkUuid" element={<StudentCodingPage />} />
        <Route
          path="/dashboard/*"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />
      </Routes>
    </>
  );
}

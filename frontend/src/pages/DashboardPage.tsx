import { AdminDashboardPage } from "./AdminDashboardPage";
import { TeacherShell } from "../components/TeacherShell";

import { useAuth } from "../contexts/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();

  if (user?.role === "admin") {
    return <AdminDashboardPage />;
  }

  return <TeacherShell />;
}

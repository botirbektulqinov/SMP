import axios from "axios";
import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext";

interface RegisterFormState {
  name: string;
  email: string;
  password: string;
  role: "teacher" | "admin";
}

export function RegisterPage() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const [form, setForm] = useState<RegisterFormState>({
    name: "",
    email: "",
    password: "",
    role: "teacher",
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);
    try {
      await register(form);
      navigate("/dashboard");
    } catch (submissionError) {
      if (axios.isAxiosError(submissionError)) {
        setError(submissionError.response?.data?.detail ?? "Unable to register.");
      } else {
        setError("Unable to register.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card panel">
        <div className="hero-copy">
          <span className="eyebrow">Workspace Registration</span>
          <h1>Teacher yoki admin workspace yarating.</h1>
          <p>Teacher test va analytics bilan ishlaydi, admin esa butun tizimni kuzatadi.</p>
        </div>

        <form className="field-stack" onSubmit={handleSubmit}>
          <label className="field">
            <span>Name</span>
            <input
              type="text"
              value={form.name}
              onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
              placeholder="Jane Teacher"
              required
            />
          </label>

          <label className="field">
            <span>Email</span>
            <input
              type="email"
              value={form.email}
              onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
              placeholder="teacher@example.com"
              required
            />
          </label>

          <div className="form-row">
            <label className="field">
              <span>Password</span>
              <input
                type="password"
                value={form.password}
                onChange={(event) =>
                  setForm((current) => ({ ...current, password: event.target.value }))
                }
                placeholder="At least 8 characters"
                required
              />
            </label>

            <label className="field">
              <span>Role</span>
              <select
                value={form.role}
                onChange={(event) =>
                  setForm((current) => ({
                    ...current,
                    role: event.target.value as "teacher" | "admin",
                  }))
                }
              >
                <option value="teacher">Teacher</option>
                <option value="admin">Admin</option>
              </select>
            </label>
          </div>

          {error ? <p className="banner banner--error">{error}</p> : null}

          <button className="primary-button" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="inline-note">
          Already registered? <Link to="/login">Go to sign in</Link>
        </p>
      </section>
    </main>
  );
}

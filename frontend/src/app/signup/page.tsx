"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, login } from "@/lib/api";
export default function SignupPage() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const router = useRouter();
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    const data = Object.fromEntries(form.entries());
    try {
      await api("/auth/register/", {
        method: "POST",
        body: JSON.stringify({ ...data, role: "STUDENT" }),
      });
      await login(String(data.username), String(data.password));
      router.replace("/dashboard/student");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Registration failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="signup-page">
      <Link href="/" className="brand">
        UniRide<span>campus, connected.</span>
      </Link>
      <section className="panel signup-panel">
        <span className="eyebrow">JOIN YOUR CAMPUS</span>
        <h1>Your journey starts here.</h1>
        <p>
          Create your student account. The transport office will assign your
          route and pickup stop.
        </p>
        <form onSubmit={submit} className="form-grid">
          {[
            ["first_name", "First name", "text"],
            ["last_name", "Last name", "text"],
            ["username", "Username", "text"],
            ["roll_number", "University roll number", "text"],
            ["email", "Email address", "email"],
            ["phone", "Phone number", "tel"],
          ].map(([name, label, type]) => (
            <label key={name}>
              {label}
              <input name={name} type={type} required={name !== "phone"} />
            </label>
          ))}
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </label>
          <label>
            Confirm password
            <input
              name="password_confirm"
              type="password"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </label>
          {error && (
            <div className="notice error full" role="alert">
              {error}
            </div>
          )}
          <button className="primary full" disabled={busy}>
            {busy ? "Creating account…" : "Create student account"}
          </button>
        </form>
        <p className="small">
          Already registered? <Link href="/login">Sign in</Link>
        </p>
      </section>
    </main>
  );
}

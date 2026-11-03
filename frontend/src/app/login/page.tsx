"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, BusFront } from "lucide-react";
import { login } from "@/lib/api";
export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const data = new FormData(event.currentTarget);
    try {
      const user = await login(
        String(data.get("username")),
        String(data.get("password")),
      );
      router.replace("/dashboard/" + user.role.toLowerCase());
    } catch (error) {
      setError(error instanceof Error ? error.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="auth-page">
      <section className="auth-story">
        <Link href="/" className="brand">
          <BusFront />
          UniRide<span>campus, connected.</span>
        </Link>
        <div>
          <span className="eyebrow">YOUR EVERYDAY JOURNEY</span>
          <h1>
            A better way
            <br />
            to get there.
          </h1>
          <p>
            Your next ride, your boarding pass, and your campus community. All
            in one place.
          </p>
        </div>
        <p className="small">Made for students. Built around the journey.</p>
      </section>
      <section className="auth-form">
        <Link href="/" className="back-link">
          ← Back to campus
        </Link>
        <span className="eyebrow">WELCOME BACK</span>
        <h2>Let’s get you moving.</h2>
        <p>Sign in to your student, driver, or transport office account.</p>
        <form onSubmit={submit}>
          <label>
            Username or email
            <input
              name="username"
              autoComplete="username"
              required
              autoFocus
              placeholder="Your university account"
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              required
            />
          </label>
          {error && (
            <div className="notice error" role="alert">
              {error}
            </div>
          )}
          <button className="primary" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
            <ArrowRight size={18} />
          </button>
        </form>
        <p className="small">
          New student? <Link href="/signup">Create an account</Link>
        </p>
        <div className="auth-note">
          Staff accounts are managed by the transport office. Contact your
          administrator for account access or a password reset.
        </div>
      </section>
    </main>
  );
}

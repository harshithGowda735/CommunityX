"use client";

import { useState } from "react";
import { useFamily } from "@/components/FamilyProvider";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const { user, loading, login, demoLogin, register } = useFamily();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"son" | "daughter">("son");
  const [timezone, setTimezone] = useState("Asia/Kolkata");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center rounded-3xl bg-[#fffdf8] p-10 text-[#657067]">
        Loading your Sakhie family workspace...
      </div>
    );
  }

  if (user) {
    return <>{children}</>;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          display_name: displayName,
          email,
          password,
          role,
          timezone,
        });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDemoLogin() {
    setSubmitting(true);
    setError(null);
    try {
      await demoLogin();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo login unavailable");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8 shadow-sm">
      <p className="text-sm font-medium text-[#a56f32]">Authorized Family Access</p>
      <h1 className="mt-1 text-3xl font-semibold text-[#27372f]">
        {mode === "login" ? "Sign in to Sakhie Family" : "Create your family account"}
      </h1>
      <p className="mt-2 text-sm text-[#657067]">
        Access is strictly protected by authenticated sessions and mother-approved pairing.
      </p>

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        {mode === "register" && (
          <>
            <div>
              <label className="block text-sm font-medium text-[#27372f]">Full name</label>
              <input
                type="text"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="e.g., Arjun or Amma"
                className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base outline-none focus:border-[#315746]"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-[#27372f]">I am her</label>
                <div className="mt-1 grid grid-cols-2 gap-2">
                  {(["son", "daughter"] as const).map((option) => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => setRole(option)}
                      className={`rounded-xl border px-3 py-2.5 text-sm font-semibold capitalize transition ${
                        role === option
                          ? "border-[#315746] bg-[#315746] text-white"
                          : "border-[#d6ccb8] bg-white text-[#27372f] hover:bg-[#fbf8f1]"
                      }`}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-[#27372f]">Timezone</label>
                <input
                  type="text"
                  required
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-3 py-2.5 text-base outline-none focus:border-[#315746]"
                />
              </div>
            </div>
          </>
        )}

        <div>
          <label className="block text-sm font-medium text-[#27372f]">Email</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base outline-none focus:border-[#315746]"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-[#27372f]">Password</label>
          <input
            type="password"
            required
            minLength={mode === "register" ? 8 : 1}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base outline-none focus:border-[#315746]"
          />
        </div>

        {error && (
          <p className="rounded-xl border border-[#ecc2bd] bg-[#fbe9e7] px-4 py-2.5 text-sm text-[#9c2f24]">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-full bg-[#315746] px-6 py-3 text-base font-semibold text-white transition hover:bg-[#264537] disabled:opacity-60"
        >
          {submitting
            ? "Please wait..."
            : mode === "login"
            ? "Sign in"
            : "Create account"}
        </button>

        {mode === "login" && (
          <div className="pt-2">
            <button
              type="button"
              disabled={submitting}
              onClick={handleDemoLogin}
              className="w-full rounded-full border border-[#D9A441] bg-[#FDF8EC] px-6 py-3 text-sm font-semibold text-[#6B4E16] transition hover:bg-[#F9EEDB] disabled:opacity-60"
            >
              Try live demo (Judge view)
            </button>
            <p className="mt-1.5 text-center text-[11px] text-[#687267]">
              Opens the live family dashboard with real device activity.
            </p>
          </div>
        )}
      </form>

      <div className="mt-5 text-center text-sm text-[#657067]">
        {mode === "login" ? (
          <>
            New to Sakhie?{" "}
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className="font-semibold text-[#315746] underline"
            >
              Create an account
            </button>
          </>
        ) : (
          <>
            Already have an account?{" "}
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className="font-semibold text-[#315746] underline"
            >
              Sign in
            </button>
          </>
        )}
      </div>
    </div>
  );
}

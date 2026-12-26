"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { type ApiError, apiPost, tokens } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [error, setError] = useState("");

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      tokens.set(await apiPost("/api/v1/auth/login", Object.fromEntries(form)));
      router.replace("/");
    } catch (failure) {
      const { status, message } = failure as ApiError;
      setError(status === 0 ? "Backend unavailable" : message);
    }
  }

  return (
    <main className="mx-auto mt-24 max-w-sm space-y-4 px-4">
      <h1 className="text-2xl font-semibold">Executive Intelligence Dashboard</h1>
      <p className="text-sm text-neutral-600">
        Sign in. Activity on this system is recorded; only work records are tracked.
      </p>
      <form onSubmit={signIn} className="space-y-3">
        <label className="block text-sm">
          Email
          <input name="email" type="email" required className="input mt-1 w-full" autoComplete="username" />
        </label>
        <label className="block text-sm">
          Password
          <input name="password" type="password" required className="input mt-1 w-full" autoComplete="current-password" />
        </label>
        <button className="btn w-full">Sign in</button>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      </form>
    </main>
  );
}

"use client";

import { useEffect, useState } from "react";

import { apiGet } from "@/lib/api";

export function BackendStatus() {
  const [message, setMessage] = useState("Checking backend…");

  useEffect(() => {
    apiGet<{ status: string }>("/health/live")
      .then(() => setMessage("Backend connected"))
      .catch(() => setMessage("Backend unavailable"));
  }, []);

  return <p role="status">{message}</p>;
}

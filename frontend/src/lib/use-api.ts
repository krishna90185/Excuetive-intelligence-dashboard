"use client";

import { useCallback, useEffect, useState } from "react";

import { ApiError, apiGet } from "./api";

export function useApi<T>(path: string | null) {
  const [state, setState] = useState<{ path: string | null; data?: T; error?: ApiError }>({
    path: null,
  });
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    if (!path) return;
    let current = true;
    apiGet<T>(path)
      .then((data) => current && setState({ path, data }))
      .catch((error: ApiError) => current && setState({ path, error }));
    return () => {
      current = false;
    };
  }, [path, version]);

  const fresh = state.path === path;
  return {
    data: fresh ? state.data : undefined,
    error: fresh ? state.error : undefined,
    loading: !!path && !fresh,
    reload,
  };
}

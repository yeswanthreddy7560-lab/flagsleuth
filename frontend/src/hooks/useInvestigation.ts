import { useEffect } from "react";
import { api } from "../lib/api";
import type { InvestigationDetail } from "../types";
import { useAsync } from "./useAsync";

export function useInvestigation(investigationId: string | undefined) {
  const state = useAsync<InvestigationDetail>(
    () => {
      if (!investigationId) {
        return Promise.reject(new Error("No investigation id was supplied."));
      }
      return api.getInvestigation(investigationId);
    },
    [investigationId]
  );

  useEffect(() => {
    if (!state.data || state.data.status !== "running") return;
    const timer = window.setInterval(() => {
      void state.reload();
    }, 1500);
    return () => window.clearInterval(timer);
  }, [state.data, state.reload]);

  return state;
}

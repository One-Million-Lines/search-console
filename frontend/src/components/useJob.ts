import { useEffect, useRef, useState } from "react";
import { api, Job } from "../api";

/**
 * Poll a backend job until it reaches a terminal state.
 * Returns the current job plus a runner that starts a new job and tracks it.
 */
export function useJobRunner(onDone?: () => void) {
  const [job, setJob] = useState<Job | null>(null);
  const [running, setRunning] = useState(false);
  const timer = useRef<number | null>(null);

  useEffect(() => () => { if (timer.current) window.clearInterval(timer.current); }, []);

  async function track(j: Job) {
    setJob(j);
    setRunning(true);
    if (timer.current) window.clearInterval(timer.current);
    timer.current = window.setInterval(async () => {
      try {
        const cur = await api.getJob(j.id);
        setJob(cur);
        if (["completed", "failed", "cancelled"].includes(cur.status)) {
          if (timer.current) window.clearInterval(timer.current);
          setRunning(false);
          onDone?.();
        }
      } catch {
        if (timer.current) window.clearInterval(timer.current);
        setRunning(false);
      }
    }, 1000);
  }

  async function run(starter: () => Promise<Job>) {
    setRunning(true);
    try {
      const j = await starter();
      await track(j);
    } catch (e) {
      setRunning(false);
      throw e;
    }
  }

  return { job, running, run };
}

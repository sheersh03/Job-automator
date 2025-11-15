"use client";

import { useEffect, useMemo, useState } from "react";
import axios from "axios";
import styles from "./page.module.css";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080").replace(/\/$/, "");
const API = `${API_BASE}/api`;

type SchedulerStatus = {
  running: boolean;
  interval_seconds: number;
};

const intervalOptions = [
  { label: "5 min cadence", value: 300, helper: "High frequency sweeps" },
  { label: "10 min cadence", value: 600, helper: "Balanced monitoring" },
  { label: "30 min cadence", value: 1800, helper: "Resource friendly" },
];

const cadenceDescription = (seconds: number) => {
  if (!seconds) return "Automatic cycle timing not configured yet.";
  if (seconds <= 300) return "Checking job feeds almost in real time.";
  if (seconds <= 900) return "A steady pace that balances speed and load.";
  return "Longer intervals to keep resources relaxed.";
};

const cadenceScore = (seconds: number) => {
  if (!seconds) return 0;
  const runsPerHour = 3600 / seconds;
  return Math.min(100, Math.round((runsPerHour / 12) * 100));
};

const formatInterval = (seconds: number) => {
  if (!seconds) return "Not scheduled";
  if (seconds < 60) return `${seconds} seconds`;
  const minutes = seconds / 60;
  if (minutes < 60) return `${minutes % 1 === 0 ? minutes : minutes.toFixed(1)} minutes`;
  const hours = minutes / 60;
  return `${hours % 1 === 0 ? hours : hours.toFixed(1)} hours`;
};

export default function DashboardPage() {
  const [status, setStatus] = useState<SchedulerStatus | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [pendingAction, setPendingAction] = useState<string>("");
  const [error, setError] = useState<string>("");

  const loadStatus = async (mode: "skeleton" | "refresh" = "refresh") => {
    try {
      setError("");
      if (mode === "skeleton") {
        setLoading(true);
      } else {
        setRefreshing(true);
      }
      const res = await axios.get(`${API}/scheduler/status`);
      setStatus(res.data);
    } catch (err) {
      console.error(err);
      setError("Cannot reach backend. Make sure backend is running.");
    } finally {
      if (mode === "skeleton") {
        setLoading(false);
      } else {
        setRefreshing(false);
      }
    }
  };

  const handleRunOnce = async () => {
    try {
      setPendingAction("run");
      await axios.post(`${API}/scheduler/run-once`);
      await loadStatus();
    } catch (err) {
      setError("Failed to run cycle.");
    } finally {
      setPendingAction("");
    }
  };

  const handleUpdateInterval = async (seconds: number) => {
    try {
      setPendingAction(`interval-${seconds}`);
      await axios.post(`${API}/scheduler/interval?seconds=${seconds}`);
      await loadStatus();
    } catch (err) {
      setError("Failed to update interval.");
    } finally {
      setPendingAction("");
    }
  };

  useEffect(() => {
    loadStatus("skeleton");
  }, []);

  const intervalSeconds = status?.interval_seconds ?? 0;
  const cadence = useMemo(() => cadenceDescription(intervalSeconds), [intervalSeconds]);
  const score = useMemo(() => cadenceScore(intervalSeconds), [intervalSeconds]);

  if (loading) {
    return (
      <main className={styles.loadingScreen}>
        <div className={styles.loader} />
        <p className={styles.loadingCopy}>Connecting to your automation hub...</p>
      </main>
    );
  }

  return (
    <main className={styles.dashboard}>
      <div className={styles.content}>
        <header className={styles.header}>
          <div>
            <p className={styles.kicker}>Automation overview</p>
            <h1 className={styles.title}>Job Application Dashboard</h1>
            <p className={styles.subtitle}>
              Keep the scheduler tuned, monitor its health, and run a manual cycle whenever you need
              instant updates.
            </p>
          </div>
          <button
            className={styles.refreshButton}
            onClick={() => loadStatus()}
            disabled={refreshing || !!pendingAction}
          >
            {refreshing ? "Refreshing…" : "Refresh status"}
          </button>
        </header>

        {error && (
          <div className={styles.alert} role="alert" aria-live="assertive">
            {error}
          </div>
        )}

        <section className={styles.metricsGrid}>
          <article className={`${styles.card} ${styles.statusCard}`}>
            <div>
              <p className={styles.cardLabel}>Scheduler</p>
              <p className={styles.cardValue}>
                {status?.running ? "Active & watching" : "Paused"}
              </p>
              <p className={styles.cardHelper}>
                {status?.running
                  ? "New opportunities are captured as soon as they surface."
                  : "Start the scheduler to resume automatic applications."}
              </p>
            </div>
            <span
              className={`${styles.statusPill} ${
                status?.running ? styles.statusOn : styles.statusOff
              }`}
            >
              {status?.running ? "Running" : "Idle"}
            </span>
          </article>

          <article className={`${styles.card} ${styles.intervalCard}`}>
            <p className={styles.cardLabel}>Current cadence</p>
            <p className={styles.intervalValue}>{formatInterval(intervalSeconds)}</p>
            <p className={styles.cardHelper}>{cadence}</p>
            <div className={styles.progressTrack} aria-hidden="true">
              <div className={styles.progressThumb} style={{ width: `${score}%` }} />
            </div>
            <div className={styles.progressMeta}>
              <span>{score}% intensity</span>
              <span>{Math.max(1, Math.round((3600 / Math.max(intervalSeconds, 1)) * 10) / 10)} cycles/hr</span>
            </div>
          </article>

          <article className={`${styles.card} ${styles.statusDetails}`}>
            <p className={styles.cardLabel}>Health insights</p>
            <ul className={styles.statusList}>
              <li>
                <span>Automation mode</span>
                <strong>{status?.running ? "Hands-free" : "Manual"}</strong>
              </li>
              <li>
                <span>Interval (seconds)</span>
                <strong>{intervalSeconds || "—"}</strong>
              </li>
              <li>
                <span>Updated</span>
                <strong>{refreshing ? "Refreshing…" : "Live"}</strong>
              </li>
            </ul>
          </article>
        </section>

        <section className={`${styles.card} ${styles.controlPanel}`}>
          <div>
            <p className={styles.cardLabel}>Manual actions</p>
            <h2 className={styles.panelTitle}>Trigger a single cycle</h2>
            <p className={styles.cardHelper}>
              Useful when you have just adjusted your filters or uploaded updated documents.
            </p>
            <div className={styles.buttonRow}>
              <button
                className={`${styles.primaryButton} ${
                  pendingAction === "run" ? styles.isLoading : ""
                }`}
                onClick={handleRunOnce}
                disabled={!!pendingAction}
              >
                {pendingAction === "run" ? "Launching…" : "Run one cycle"}
              </button>
              <button
                className={styles.ghostButton}
                onClick={() => loadStatus()}
                disabled={refreshing || !!pendingAction}
              >
                {refreshing ? "Syncing…" : "Sync status"}
              </button>
            </div>
          </div>
          <div className={styles.divider} />
          <div>
            <p className={styles.cardLabel}>Cadence presets</p>
            <div className={styles.intervalButtons}>
              {intervalOptions.map((option) => {
                const active = intervalSeconds === option.value;
                const loadingState = pendingAction === `interval-${option.value}`;
                return (
                  <button
                    key={option.value}
                    className={`${styles.secondaryButton} ${active ? styles.activeInterval : ""} ${
                      loadingState ? styles.isLoading : ""
                    }`}
                    onClick={() => handleUpdateInterval(option.value)}
                    disabled={!!pendingAction || active}
                  >
                    <span>{option.label}</span>
                    <small>{option.helper}</small>
                  </button>
                );
              })}
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}

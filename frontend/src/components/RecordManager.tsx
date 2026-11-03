"use client";
import { useCallback, useEffect, useRef, useState, useId } from "react";
import {
  Plus,
  Search,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  X,
  Pencil,
  Archive,
} from "lucide-react";
import { api, Json, Page, Row } from "@/lib/api";
export interface Field {
  name: string;
  label: string;
  type?:
    | "text"
    | "number"
    | "email"
    | "password"
    | "time"
    | "date"
    | "checkbox"
    | "textarea"
    | "json"
    | "select";
  options?: { value: string; label: string }[];
  required?: boolean;
  default?: string | number | boolean;
}
export interface ResourceConfig {
  title: string;
  path: string;
  columns: { key: string; label: string }[];
  fields?: Field[];
  defaults?: Record<string, Json>;
  archive?: boolean;
  profile?: boolean;
}
export function at(
  row: Row | Record<string, Json>,
  path: string,
): Json | undefined {
  let value: Json = row;
  for (const key of path.split(".")) {
    if (typeof value !== "object" || value === null || Array.isArray(value))
      return undefined;
    value = value[key];
  }
  return value;
}
export function display(value: Json | undefined): string {
  if (value === undefined || value === null || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
export function Dialog({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    ref.current?.showModal();
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
    };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      className="workspace-dialog"
      onCancel={onClose}
      onClick={(event) => {
        if (event.target === ref.current) onClose();
      }}
    >
      <div className="dialog-heading">
        <h2 id={titleId}>{title}</h2>
        <button
          className="icon-button"
          onClick={onClose}
          aria-label="Close dialog"
        >
          <X />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Fields({
  fields,
  row,
  editing = false,
}: {
  fields: Field[];
  row?: Row;
  editing?: boolean;
}) {
  return (
    <>
      {fields.map((field) => {
        const value = row
          ? (at(row, field.name) ??
            (field.name === "roll_number"
              ? at(row, "student_profile.roll_number")
              : field.name === "stop_id"
                ? at(row, "stop.id")
                : undefined))
          : field.default;
        const required =
          field.required !== false && !(field.type === "password" && editing);
        if (field.type === "checkbox")
          return (
            <label className="check-field" key={field.name}>
              <input
                name={field.name}
                type="checkbox"
                defaultChecked={value === undefined ? true : Boolean(value)}
              />
              {field.label}
            </label>
          );
        return (
          <label key={field.name}>
            {field.label}
            {field.type === "select" ? (
              <select
                name={field.name}
                required={required}
                defaultValue={value === null ? "" : String(value ?? "")}
              >
                <option value="">Select…</option>
                {field.options?.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            ) : field.type === "textarea" || field.type === "json" ? (
              <textarea
                rows={3}
                name={field.name}
                required={required}
                defaultValue={
                  field.type === "json"
                    ? JSON.stringify(value ?? [])
                    : String(value ?? "")
                }
              />
            ) : (
              <input
                name={field.name}
                type={field.type || "text"}
                required={required}
                defaultValue={
                  field.type === "password" ? "" : String(value ?? "")
                }
                min={
                  field.type === "number" &&
                  !["latitude", "longitude"].includes(field.name)
                    ? 0
                    : undefined
                }
                step={field.type === "number" ? "any" : undefined}
                autoComplete={
                  field.type === "password" ? "new-password" : undefined
                }
              />
            )}
          </label>
        );
      })}
    </>
  );
}
export function formPayload(
  form: HTMLFormElement,
  fields: Field[],
): Record<string, Json> {
  const data = new FormData(form);
  const result: Record<string, Json> = {};
  for (const field of fields) {
    const raw = String(data.get(field.name) ?? "");
    if (field.type === "password" && !raw) continue;
    if (field.type === "checkbox") result[field.name] = data.has(field.name);
    else if (field.type === "number")
      result[field.name] = raw ? Number(raw) : null;
    else if (field.type === "json")
      result[field.name] = JSON.parse(raw || "[]") as Json;
    else if (
      field.type === "select" &&
      field.options?.every((o) => /^\d+$/.test(o.value))
    )
      result[field.name] = raw ? Number(raw) : null;
    else result[field.name] = raw;
  }
  for (const key of Object.keys(result)) {
    if (key.includes(".")) {
      const [parent, child] = key.split(".");
      result[parent] = {
        ...(typeof result[parent] === "object" && result[parent] !== null
          ? (result[parent] as Record<string, Json>)
          : {}),
        [child]: result[key],
      };
      delete result[key];
    }
  }
  return result;
}
export function MutationForm({
  fields,
  path,
  method = "POST",
  row,
  defaults = {},
  onSaved,
  submitLabel = "Save changes",
}: {
  fields: Field[];
  path: string;
  method?: string;
  row?: Row;
  defaults?: Record<string, Json>;
  onSaved: () => void;
  submitLabel?: string;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await api(path, {
        method,
        body: JSON.stringify({
          ...formPayload(event.currentTarget, fields),
          ...defaults,
        }),
      });
      onSaved();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit} className="form-grid">
      <Fields fields={fields} row={row} editing={method === "PATCH"} />
      {error && (
        <div className="notice error full" role="alert">
          {error}
        </div>
      )}
      <button className="primary full" disabled={busy}>
        {busy ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}
export default function RecordManager({
  config,
  extraQuery = "",
  onChange,
  onProfile,
  actions,
}: {
  config: ResourceConfig;
  extraQuery?: string;
  onChange?: () => void;
  onProfile?: (row: Row) => void;
  actions?: (row: Row, refresh: () => void) => React.ReactNode;
}) {
  const [data, setData] = useState<Page<Row>>({
    count: 0,
    next: null,
    previous: null,
    results: [],
  });
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [edit, setEdit] = useState<Row | null | undefined>(undefined);
  const [remove, setRemove] = useState<Row | null>(null);
  const [revision, setRevision] = useState(0);
  const refresh = useCallback(() => {
    setRevision((v) => v + 1);
    onChange?.();
  }, [onChange]);
  useEffect(() => {
    const timeout = setTimeout(() => {
      setQuery(search);
      setPage(1);
    }, 250);
    return () => clearTimeout(timeout);
  }, [search]);
  useEffect(() => {
    setPage(1);
    setSearch("");
  }, [config.path]);
  useEffect(() => {
    const controller = new AbortController();
    setBusy(true);
    setError("");
    const separator = config.path.includes("?") ? "&" : "?";
    api<Page<Row>>(
      config.path +
        separator +
        "page=" +
        page +
        "&search=" +
        encodeURIComponent(query) +
        extraQuery,
      { signal: controller.signal },
    )
      .then(setData)
      .catch((e) => {
        if (!controller.signal.aborted) setError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setBusy(false);
      });
    return () => controller.abort();
  }, [config.path, page, query, extraQuery, revision]);
  const base = config.path.split("?")[0];
  async function archive() {
    if (!remove) return;
    setBusy(true);
    try {
      await api(base + remove.id + "/", { method: "DELETE" });
      setRemove(null);
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel resource-panel">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">DIRECTORY</span>
          <h2>
            {config.title}
            <span className="count-pill">{data.count.toLocaleString()}</span>
          </h2>
        </div>
        <div className="toolbar">
          <button
            className="icon-button"
            title="Refresh"
            aria-label="Refresh records"
            onClick={refresh}
          >
            <RefreshCw size={17} />
          </button>
          {config.fields && (
            <button className="primary" onClick={() => setEdit(null)}>
              <Plus size={16} />
              Add record
            </button>
          )}
        </div>
      </div>
      <div className="search-box">
        <Search size={17} />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={"Search " + config.title.toLowerCase() + "…"}
          aria-label={"Search " + config.title}
        />
      </div>
      {error && (
        <div className="notice error" role="alert">
          {error}
          <button onClick={refresh}>Retry</button>
        </div>
      )}
      <div className="table-scroll" aria-busy={busy}>
        <table>
          <thead>
            <tr>
              {config.columns.map((c) => (
                <th key={c.key}>{c.label}</th>
              ))}
              {(config.fields || actions || onProfile) && <th>Actions</th>}
            </tr>
          </thead>
          <tbody>
            {data.results.map((row) => (
              <tr key={row.id}>
                {config.columns.map((c) => (
                  <td key={c.key}>
                    {["status", "sentiment_label", "is_active"].includes(
                      c.key,
                    ) ? (
                      <span
                        className={
                          "status-pill " + display(at(row, c.key)).toLowerCase()
                        }
                      >
                        {display(at(row, c.key)).replaceAll("_", " ")}
                      </span>
                    ) : (
                      display(at(row, c.key))
                    )}
                  </td>
                ))}
                {(config.fields || actions || onProfile) && (
                  <td>
                    <div className="row-actions">
                      {config.fields && (
                        <button
                          className="icon-button"
                          aria-label={"Edit record " + row.id}
                          onClick={() => setEdit(row)}
                        >
                          <Pencil size={15} />
                        </button>
                      )}
                      {onProfile && (
                        <button
                          className="text-button"
                          onClick={() => onProfile(row)}
                        >
                          Profile
                        </button>
                      )}
                      {config.archive && (
                        <button
                          className="icon-button"
                          aria-label={"Archive record " + row.id}
                          onClick={() => setRemove(row)}
                        >
                          <Archive size={15} />
                        </button>
                      )}
                      {actions?.(row, refresh)}
                    </div>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
        {!busy && !data.results.length && (
          <div className="empty-state">
            <h3>No records found</h3>
            <p>Try another search or add your first record.</p>
          </div>
        )}
        {busy && <div className="table-loading">Loading records…</div>}
      </div>
      <div className="pagination">
        <span>
          {data.count.toLocaleString()} records • Page {page}
        </span>
        <div>
          <button
            disabled={!data.previous || busy}
            onClick={() => setPage((p) => p - 1)}
            aria-label="Previous page"
          >
            <ChevronLeft size={18} />
          </button>
          <button
            disabled={!data.next || busy}
            onClick={() => setPage((p) => p + 1)}
            aria-label="Next page"
          >
            <ChevronRight size={18} />
          </button>
        </div>
      </div>
      {edit !== undefined && config.fields && (
        <Dialog
          title={
            edit
              ? "Edit " + config.title.toLowerCase()
              : "Add " + config.title.toLowerCase()
          }
          onClose={() => setEdit(undefined)}
        >
          <MutationForm
            fields={config.fields}
            path={edit ? base + edit.id + "/" : base}
            method={edit ? "PATCH" : "POST"}
            row={edit || undefined}
            defaults={config.defaults}
            onSaved={() => {
              setEdit(undefined);
              refresh();
            }}
          />
        </Dialog>
      )}
      {remove && (
        <Dialog title="Archive this record?" onClose={() => setRemove(null)}>
          <p>
            It will no longer be available for new operations. Historical
            records are retained.
          </p>
          <button className="danger-button" onClick={archive} disabled={busy}>
            Archive record
          </button>
        </Dialog>
      )}
    </section>
  );
}

// Vercel demo storage: only validated check-in metadata in this tab, never a prescription.
const KEY = "ss-tab-checkins";
const validTime = (value) => typeof value === "string" && /^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/.test(value);
const validDay = (value) => {
  if (value === null) return true;
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const parsed = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
};
const fail = (status) => { throw Object.assign(new Error(`HTTP ${status}`), {status}); };
export function createTabReminders(storage) {
  let items = [], saved = true;
  try {
    const data = JSON.parse(storage.getItem(KEY) || "[]");
    if (Array.isArray(data)) {
      for (const item of data.slice(0, 100)) {
        if (!item || !Number.isSafeInteger(item.id) || item.id < 1 || !validTime(item.time)
          || typeof item.demo !== "boolean" || !validDay(item.completed_on)) continue;
        if (items.some((old) => old.id === item.id || (old.time === item.time && old.demo === item.demo))) continue;
        items.push({id: item.id, time: item.time, demo: item.demo, completed_on: item.completed_on});
      }
    }
  } catch { saved = false; }
  const persist = () => {
    try { storage.setItem(KEY, JSON.stringify(items)); saved = true; }
    catch { saved = false; }
  };
  return {
    get saved() { return saved; },
    request(path, options = {}) {
      const method = options.method || "GET";
      if (path === "/api/reminders" && method === "GET") return items.map((item) => ({...item}));
      const match = /^\/api\/reminders\/([1-9][0-9]*)$/.exec(path);
      const id = match ? Number(match[1]) : null;
      let current = id === null ? null : items.find((item) => item.id === id);
      if (match && !current) fail(404);
      if (method === "DELETE" && match) {
        items = items.filter((item) => item.id !== id); persist(); return null;
      }
      let body;
      try { body = JSON.parse(options.body); } catch { fail(422); }
      if (!body || body.confirmed !== true) fail(422);
      const fields = method === "POST" ? ["time", "demo", "confirmed"] : ["time", "completed_on", "confirmed"];
      if (Object.keys(body).some((key) => !fields.includes(key))) fail(422);
      if (("time" in body && !validTime(body.time)) || ("completed_on" in body && !validDay(body.completed_on))) fail(422);
      if (method === "POST" && path === "/api/reminders") {
        if (!validTime(body.time) || ("demo" in body && typeof body.demo !== "boolean")) fail(422);
        if (items.length >= 100) fail(429);
        current = {id: Math.max(Date.now(), ...items.map((item) => item.id + 1)), time: body.time, demo: body.demo || false, completed_on: null};
      } else if (method === "PATCH" && match) {
        if (!("time" in body) && !("completed_on" in body)) fail(422);
        current = {...current, time: body.time ?? current.time,
          completed_on: "completed_on" in body ? body.completed_on : "time" in body ? null : current.completed_on};
      } else fail(404);
      if (items.some((item) => item.id !== current.id && item.time === current.time && item.demo === current.demo)) fail(409);
      items = [...items.filter((item) => item.id !== current.id), current].sort((a, b) => a.time.localeCompare(b.time));
      persist();
      return {...current};
    },
  };
}

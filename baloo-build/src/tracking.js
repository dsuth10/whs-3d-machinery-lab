// SCORM 1.2 (Totara LMS native: window/parent/opener API discovery) + xAPI graceful offline runtime.

function findScormApiInChain(win) {
  let cur = win;
  let tries = 0;
  while (cur && tries < 500) {
    tries++;
    try {
      if (cur.API && typeof cur.API.LMSInitialize === "function") return cur.API;
      if (!cur.parent || cur.parent === cur) break;
      cur = cur.parent;
    } catch {
      break;
    }
  }
  return null;
}

function discoverScormApi() {
  const direct = findScormApiInChain(window);
  if (direct) return direct;
  try {
    if (window.opener) return findScormApiInChain(window.opener);
  } catch {
    // cross-origin opener
  }
  return null;
}

function getXapiParams() {
  try {
    const p = new URLSearchParams(window.location.search);
    const endpoint = p.get("endpoint");
    const auth = p.get("auth");
    const actor = p.get("actor");
    if (endpoint && auth && actor) {
      return {
        endpoint: endpoint.replace(/\/+$/, ""),
        auth,
        actor: JSON.parse(actor),
        registration: p.get("registration") || null,
        activityId: p.get("activity_id") || null
      };
    }
  } catch {
    // ignore malformed params
  }
  return null;
}

export function createTracker(courseMode, activityId, activityTitle, onNotice) {
  let scormApi = null;
  let scormInitialized = false;
  let finished = false;
  const xapi = courseMode === "xapi" ? getXapiParams() : null;

  function init() {
    if (courseMode === "scorm" || courseMode === "auto") {
      scormApi = discoverScormApi();
      if (scormApi) {
        try {
          const ok = String(scormApi.LMSInitialize("")).toLowerCase() === "true";
          scormInitialized = ok;
          if (ok) {
            scormApi.LMSSetValue("cmi.core.lesson_status", "incomplete");
            scormApi.LMSCommit("");
          }
        } catch {
          scormInitialized = false;
        }
      }
    }

    if (courseMode === "xapi" && !xapi && typeof onNotice === "function") {
      onNotice("Offline practice mode — no LRS connected; interactions stay local.");
    }

    const handleUnload = () => finish();
    window.addEventListener("pagehide", handleUnload);
    window.addEventListener("beforeunload", handleUnload);
  }

  function reportProgress({ completed, hasScore, scorePercent }) {
    if (scormApi && scormInitialized && !finished) {
      try {
        if (hasScore) {
          scormApi.LMSSetValue("cmi.core.score.min", "0");
          scormApi.LMSSetValue("cmi.core.score.max", "100");
          scormApi.LMSSetValue("cmi.core.score.raw", String(Math.round(scorePercent)));
        }
        scormApi.LMSSetValue("cmi.core.lesson_status", completed ? "completed" : "incomplete");
        const committed = String(scormApi.LMSCommit("")).toLowerCase() === "true";
        if (!committed && typeof onNotice === "function") {
          onNotice("LMS did not confirm saving your progress — keep this window open or retry.");
        }
      } catch {
        if (typeof onNotice === "function") {
          onNotice("LMS did not confirm saving your progress.");
        }
      }
    }

    if (xapi && completed) {
      sendXapiCompleted(xapi, activityId, activityTitle, hasScore, scorePercent, onNotice);
    }
  }

  function finish() {
    if (finished) return;
    finished = true;
    if (scormApi && scormInitialized) {
      try {
        scormApi.LMSSetValue("cmi.core.exit", "");
        scormApi.LMSCommit("");
        scormApi.LMSFinish("");
      } catch {
        // ignore unload errors
      }
    }
  }

  return {
    init,
    reportProgress,
    finish,
    isScormConnected: () => Boolean(scormApi && scormInitialized),
    isXapiConnected: () => Boolean(xapi)
  };
}

async function sendXapiCompleted(xapi, activityId, title, hasScore, scorePercent, onNotice) {
  const statement = {
    actor: xapi.actor,
    verb: { id: "http://adlnet.gov/expapi/verbs/completed", display: { "en-AU": "completed" } },
    object: {
      id: xapi.activityId || activityId || "https://douglassutherland.com/whs/baloo-build/activity",
      definition: { name: { "en-AU": title || "Baloo Build Inspection" } }
    },
    result: {
      completion: true,
      ...(hasScore ? { score: { scaled: Number((scorePercent / 100).toFixed(2)), raw: Math.round(scorePercent), min: 0, max: 100 } } : {})
    },
    ...(xapi.registration ? { context: { registration: xapi.registration } } : {})
  };
  try {
    const res = await fetch(`${xapi.endpoint}/statements`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Experience-API-Version": "1.0.3",
        "Authorization": xapi.auth
      },
      body: JSON.stringify(statement)
    });
    if (!res.ok && typeof onNotice === "function") {
      onNotice("LRS did not confirm saving your completion statement.");
    }
  } catch {
    if (typeof onNotice === "function") {
      onNotice("LRS unreachable — continuing in offline mode.");
    }
  }
}

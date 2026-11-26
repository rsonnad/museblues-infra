// The config site — config.<your-domain> is the only host.
// Live example: the original instance of this setup runs at config.museblues.com.
// "/" serves a readable HTML rendering of the config skill; the canonical
// skill itself stays a strict plain-text file at /SKILL.md and
// /muse-config.txt. The only other page is /features, the features picker
// for signed-in humans. Everything else is a plain 404. No tracking, no
// logging of visitors.
// (Any earlier spec host is retired — no redirect is served for it.)
//
// Agent link: after the human signs
// in once through Cloudflare Access, the page shows a ready-to-paste prompt
// containing a durable token URL — /a/<token>/agent.md (the agent view:
// plain markdown, versioned with version + date + canonical-skill checksum
// in its header, ETag-served so an update check is one conditional fetch),
// plus /a/<token>/SKILL.md and /a/<token>/ for the readable page. A
// path-specific Access application bypasses the login
// for /a/* only, so the token in the URL is the authorization: the agent
// fetches it with no login, ever. The token has no expiry; it is revoked by
// rotating the AGENT_TOKEN Pages secret and redeploying. Any /a/ path with
// a wrong or missing token is a plain 404, indistinguishable from any
// other missing page.
export async function onRequest(context) {
  const { request, env } = context;
  const url = new URL(request.url);
  const path = url.pathname;

  function tokenOk(given) {
    const expected = env.AGENT_TOKEN || "";
    if (!expected || !given || given.length !== expected.length) return false;
    let diff = 0;
    for (let i = 0; i < expected.length; i++) diff |= given.charCodeAt(i) ^ expected.charCodeAt(i);
    return diff === 0;
  }

  async function sha256hex(s) {
    const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
    return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }

  async function serveAsset(assetPath, contentType) {
    const assetUrl = new URL(assetPath, url);
    let res;
    if (env.ASSETS) {
      res = await env.ASSETS.fetch(new Request(assetUrl, { method: "GET" }));
    } else {
      res = await context.next(new Request(assetUrl, { method: "GET" }));
    }
    if (res && res.status === 200) {
      let body = await res.text();
      // Fill the agent-prompt placeholders on the HTML page. Only requests
      // that already passed Access (or the token check below) reach this,
      // so the token is shown solely to people already authorized.
      if (contentType.startsWith("text/html") && env.AGENT_TOKEN) {
        body = body.split("__AGENT_TOKEN__").join(env.AGENT_TOKEN);
      }
      const headers = { "content-type": contentType, "cache-control": "public, max-age=300" };
      // The agent view is versioned in its own header; the ETag makes the
      // update check one cheap conditional request (304 = unchanged).
      if (assetPath === "/agent.md") {
        const etag = '"' + (await sha256hex(body)) + '"';
        headers["etag"] = etag;
        headers["cache-control"] = "public, max-age=0, must-revalidate";
        if (request.headers.get("if-none-match") === etag) {
          return new Response(null, { status: 304, headers });
        }
      }
      return new Response(body, { status: 200, headers });
    }
    return null;
  }

  function notFound() {
    return new Response("Not found.\n", {
      status: 404,
      headers: { "content-type": "text/plain; charset=utf-8" },
    });
  }

  // Features picker: a signed-in human ticks the features they want; the
  // page builds their agent prompt from the picks. Picks are saved per
  // sign-in email in D1 (table config_feature_picks) so the page remembers
  // them; the prompt itself is what the agent actually uses, so saving is
  // a convenience, never a dependency. Identity comes from the Access
  // header; the token path uses the fixed identity "agent-link".
  async function picksGet(identity) {
    if (!env.DB || !identity) return { picks: null };
    try {
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS config_feature_picks (email TEXT PRIMARY KEY, picks TEXT, updated_at TEXT)").run();
      const row = await env.DB.prepare("SELECT picks FROM config_feature_picks WHERE email = ?").bind(identity).first();
      return { picks: row && row.picks ? JSON.parse(row.picks) : null };
    } catch (e) { return { picks: null }; }
  }
  async function picksSave(identity, body) {
    if (!env.DB || !identity) return { saved: false };
    try {
      const picks = Array.isArray(body && body.picks) ? body.picks.filter((x) => typeof x === "string").slice(0, 64) : [];
      await env.DB.prepare("CREATE TABLE IF NOT EXISTS config_feature_picks (email TEXT PRIMARY KEY, picks TEXT, updated_at TEXT)").run();
      await env.DB.prepare("INSERT INTO config_feature_picks (email, picks, updated_at) VALUES (?, ?, ?) ON CONFLICT(email) DO UPDATE SET picks = excluded.picks, updated_at = excluded.updated_at")
        .bind(identity, JSON.stringify(picks), new Date().toISOString()).run();
      return { saved: true, count: picks.length };
    } catch (e) { return { saved: false }; }
  }
  function json(obj, status) {
    return new Response(JSON.stringify(obj), { status: status || 200, headers: { "content-type": "application/json", "cache-control": "no-store" } });
  }
  async function featuresRoute(rest, identity) {
    if (rest === "features" || rest === "features/") {
      const r = await serveAsset("/features.html", "text/html; charset=utf-8");
      if (r) return r;
      return notFound();
    }
    if (rest === "features/picks" && request.method === "GET") return json(await picksGet(identity));
    if (rest === "features/save" && request.method === "POST") {
      let body = null;
      try { body = await request.json(); } catch (e) {}
      return json(await picksSave(identity, body));
    }
    return null;
  }

  // Token path: /a/<token>[/SKILL.md|/muse-config.txt|/]
  if (path === "/a" || path.startsWith("/a/")) {
    const parts = path.split("/").filter((s) => s.length > 0); // ["a", token, rest?]
    const given = parts[1] || "";
    if (!tokenOk(given)) return notFound();
    const rest = parts.slice(2).join("/");
    const fr = await featuresRoute(rest, "agent-link");
    if (fr) return fr;
    if (rest === "" ) {
      const r = await serveAsset("/index.html", "text/html; charset=utf-8");
      if (r) return r;
    }
    if (rest === "agent.md") {
      const r = await serveAsset("/agent.md", "text/markdown; charset=utf-8");
      if (r) return r;
    }
    if (rest === "SKILL.md" || rest === "muse-config.txt") {
      const r = await serveAsset("/SKILL.md", "text/plain; charset=utf-8");
      if (r) return r;
    }
    return notFound();
  }

  // Features picker for signed-in humans (Access has already let them in).
  {
    const identity = request.headers.get("cf-access-authenticated-user-email") || "";
    const rest = path.replace(/^\//, "");
    const fr = await featuresRoute(rest, identity);
    if (fr) return fr;
  }
  if (path === "/agent.md") {
    const r = await serveAsset("/agent.md", "text/markdown; charset=utf-8");
    if (r) return r;
  }
  if (path === "/SKILL.md" || path === "/muse-config.txt") {
    const r = await serveAsset("/SKILL.md", "text/plain; charset=utf-8");
    if (r) return r;
  }
  if (path === "/" || path === "/index.html" || path === "/musesetup" || path === "/musesetup/") {
    const r = await serveAsset("/index.html", "text/html; charset=utf-8");
    if (r) return r;
  }
  return notFound();
}

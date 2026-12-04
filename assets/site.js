/* AI Site Scan 4.1: the header of every page except the home page.
   It shows the login state that the home page saves (aiSiteScan.me.v1) and the History count.
   It loads nothing else: no login library, no analytics. */
(() => {
  "use strict";
  const $ = (s) => document.querySelector(s);
  let me = null, hist = 0;
  try {
    /* the Supabase session key (sb-<project>-auth-token) says a login exists; the home page keeps it fresh */
    const session = Object.keys(localStorage).some((k) => /^sb-.+-auth-token$/.test(k));
    if (session) me = JSON.parse(localStorage.getItem("aiSiteScan.me.v1") || "null");
    hist = JSON.parse(localStorage.getItem("aiSiteScan.history.v1") || "[]").length || 0;
  } catch (e) { me = null; }

  const count = $("#hcount");
  if (count && hist) { count.textContent = String(hist); count.classList.remove("hide"); }

  const wrap = $("#acctWrap"), chip = $("#acctChip"), menu = $("#acctMenu"), tab = $("#tabAcct");
  if (wrap && me && typeof me.email === "string" && me.email) {
    const email = me.email, nm = email.split("@")[0] || "You";
    $("#acctAv").textContent = nm[0].toUpperCase();
    $("#acctName").textContent = nm;
    $("#acctPlanLbl").textContent = me.plan || (me.pro ? "Pro" : "Free plan");
    $("#amName").textContent = nm;
    $("#amEmail").textContent = email;
    chip.setAttribute("aria-label", "Account menu for " + email);
    const badges = $("#amBadges"), b1 = document.createElement("span");
    b1.textContent = me.pro ? "Pro" : "Free plan"; badges.append(b1);
    if (me.sites > 0) { const b2 = document.createElement("span"); b2.className = "okb"; b2.textContent = me.sites + (me.sites > 1 ? " sites" : " site") + (me.paid ? " unlocked" : " with a full report"); badges.append(b2); }
    /* paid plans are off by default: "Upgrade" shows only while they are on sale, receipts only for buyers */
    if (me.paid && !me.pro && $("#amPro")) $("#amPro").classList.remove("hide");
    if ((me.paid || me.bought) && $("#amPortal")) $("#amPortal").classList.remove("hide");
    /* the owner's account sees a link to /admin. Only a shortcut: /api/admin checks the login on the server. */
    if (email.toLowerCase() === "daniel.rojansky@gmail.com" && $("#amAdmin")) $("#amAdmin").classList.remove("hide");
    if (tab) tab.textContent = "My sites";
    wrap.classList.remove("hide");
  }

  const close = () => { if (menu && !menu.classList.contains("hide")) { menu.classList.add("hide"); chip.setAttribute("aria-expanded", "false"); } };
  if (chip && menu) {
    chip.addEventListener("click", (e) => {
      e.stopPropagation();
      const open = menu.classList.contains("hide");
      menu.classList.toggle("hide", !open); chip.setAttribute("aria-expanded", String(open));
      if (open) { const first = menu.querySelector("a"); if (first) first.focus(); }
    });
    document.addEventListener("click", (e) => { if (!e.target.closest("#acctWrap")) close(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !menu.classList.contains("hide")) { close(); chip.focus(); } });
  }

  /* "Scan your site free" links go to the scan box at the end of the page: put the cursor in it */
  document.addEventListener("click", (e) => {
    if (e.target.closest('a[href="#scan"]')) setTimeout(() => { const u = $("#su"); if (u) u.focus({ preventScroll: true }); }, 400);
  });

  /* table of contents: mark the section that is on screen */
  const links = [...document.querySelectorAll(".toc a[href^='#']")];
  const heads = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1))));
  if (links.length && heads.every(Boolean)) {
    let queued = false;
    const pick = () => {
      queued = false;
      let cur = 0;
      heads.forEach((h, i) => { if (h.getBoundingClientRect().top < window.innerHeight * 0.4) cur = i; });
      links.forEach((a, i) => { if (i === cur) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
    };
    window.addEventListener("scroll", () => { if (!queued) { queued = true; requestAnimationFrame(pick); } }, { passive: true });
    pick();
  }
})();

const $ = (s) => document.querySelector(s);
const mobileNav = matchMedia("(max-width: 800px)");
const hoverCapable = matchMedia("(any-hover: hover)");
const phoneNav = matchMedia("(max-width: 600px)");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const dock = $(".dock");
const dockButtons = [...dock.querySelectorAll("button")];
dock.hidden = false;
let activeMenu, closeTimer;

function mouseHover(event) {
  return hoverCapable.matches && event.pointerType === "mouse";
}

function closeMenu() {
  clearTimeout(closeTimer);
  if (!activeMenu) return;
  activeMenu.button.setAttribute("aria-expanded", "false");
  activeMenu.panel.inert = true;
  activeMenu.panel.hidden = true;
  dock.style.removeProperty("--open-slot");
  activeMenu = null;
}

function openMenu(button, panel, mode) {
  clearTimeout(closeTimer);
  if (activeMenu?.button !== button) closeMenu();
  activeMenu = { button, panel, mode };
  if (dock.contains(button)) {
    dock.style.setProperty("--open-slot", dockButtons.indexOf(button));
  }
  button.setAttribute("aria-expanded", "true");
  panel.inert = false;
  panel.hidden = false;
  if (mode === "keyboard") panel.querySelector("a").focus();
}

document.querySelectorAll("nav button").forEach((button) => {
  const panel = document.getElementById(button.getAttribute("aria-controls"));
  const group = button.closest(".dropdown");
  if (group) {
    group.addEventListener("pointerenter", (event) => {
      if (!mouseHover(event)) return;
      if (activeMenu?.panel.contains(document.activeElement)) return;
      openMenu(button, panel, "hover");
    });
    group.addEventListener("pointerleave", (event) => {
      if (
        mouseHover(event) &&
        activeMenu?.button === button &&
        activeMenu.mode === "hover" &&
        !panel.contains(document.activeElement)
      )
        closeTimer = setTimeout(closeMenu, 120);
    });
  }
  button.addEventListener("click", (event) => {
    if (group && mouseHover(event) && event.detail) return;
    if (activeMenu?.button === button && activeMenu.mode !== "hover")
      closeMenu();
    else openMenu(button, panel, event.detail ? "tap" : "keyboard");
  });
  button.addEventListener("keydown", (event) => {
    if (
      event.key !== "ArrowDown" &&
      !(event.key === "ArrowUp" && dock.contains(button))
    )
      return;
    event.preventDefault();
    openMenu(button, panel, "keyboard");
  });
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && activeMenu) {
    const { button, panel } = activeMenu;
    if (panel.contains(document.activeElement)) button.focus();
    closeMenu();
  }
});
for (const event of ["click", "focusin"]) {
  document.addEventListener(event, ({ target }) => {
    if (!activeMenu) return;
    const { button, panel } = activeMenu;
    if (
      (!button.contains(target) && !panel.contains(target)) ||
      (event === "click" && target.closest("a"))
    )
      closeMenu();
    else if (panel.contains(target)) clearTimeout(closeTimer);
  });
}
phoneNav.addEventListener("change", closeMenu);
mobileNav.addEventListener("change", closeMenu);
hoverCapable.addEventListener("change", closeMenu);

document.querySelectorAll(".copy").forEach(
  (button) =>
    (button.onclick = async () => {
      const status = button.querySelector("span"),
        code = button.previousElementSibling;
      try {
        await navigator.clipboard.writeText(code.textContent);
        status.textContent = "✓ Copied";
      } catch {
        getSelection().selectAllChildren(code);
        status.textContent = "Select and copy";
      }
      clearTimeout(button.timer);
      button.timer = setTimeout(() => (status.textContent = ""), 1800);
    }),
);
const commands = [
  "uv tool install envstash",
  "pipx install envstash",
  "pip install envstash",
  "uvx envstash init",
];
const help = [
  $(".example p")?.textContent,
  "Encrypt .env locally and upload it to your bucket. Confirm before replacing an existing object.",
  "Retrieve the file for this repository and decrypt it locally. Confirm before replacing an existing file.",
  "Confirm deletion and verify your master password to remove the remote object.",
  "Remove your local configuration directory and print the command to uninstall the package.",
];
document.querySelectorAll(".choices").forEach((group) => {
  const buttons = group.querySelectorAll("button");
  buttons.forEach(
    (b, i) =>
      (b.onclick = () => {
        buttons.forEach((x) => x.setAttribute("aria-pressed", x === b));
        if (group.closest("figure")) {
          $("figure").classList.toggle("reverse", i === 1);
          $("figcaption code").textContent =
            "envstash " + b.textContent.toLowerCase();
        } else if (group.closest(".picker"))
          $(".picker code").textContent = commands[i];
        else {
          $(".example code").textContent = "envstash " + b.textContent;
          $(".example p").textContent = help[i];
        }
      }),
  );
});
const targets = [...document.querySelectorAll('aside a[href^="#"]')]
  .map((link) => ({ link, el: link.hash ? $(link.hash) : null }))
  .filter((item) => item.el);
let activeTarget = null;
let scrollFrame = 0;
function track() {
  scrollFrame = 0;
  let current = targets[0];
  for (const item of targets) {
    if (item.el.getBoundingClientRect().top < 160) current = item;
  }
  if (current === activeTarget) return;
  activeTarget?.link.removeAttribute("aria-current");
  current.link.setAttribute("aria-current", "location");
  activeTarget = current;
}
if (targets.length) {
  track();
  addEventListener(
    "scroll",
    () => {
      if (!scrollFrame) scrollFrame = requestAnimationFrame(track);
    },
    { passive: true },
  );
}
const pageIndex = $(".pageindex");
if (pageIndex) {
  document
    .querySelectorAll(".pageindex a")
    .forEach((a) => (a.onclick = () => (pageIndex.open = false)));
}
document.querySelectorAll(".picker code, .example p").forEach((node) => {
  new MutationObserver(() => {
    if (!reducedMotion.matches)
      node.animate([{ opacity: 0.35 }, { opacity: 1 }], { duration: 220 });
  }).observe(node, { childList: true });
});

const progress = document.createElement("div");
progress.className = "nav-progress";
progress.setAttribute("aria-hidden", "true");
document.body.prepend(progress);

let progressValue = 0;
let progressFrame = 0;
let trickleTimer = 0;
let resetTimer = 0;

function resetProgress() {
  cancelAnimationFrame(progressFrame);
  clearTimeout(trickleTimer);
  clearTimeout(resetTimer);
  progressFrame = trickleTimer = resetTimer = 0;
  progressValue = 0;
  progress.classList.remove("is-active", "is-loading");
  progress.style.transform = "scaleX(0)";
}

function scheduleTrickle() {
  clearTimeout(trickleTimer);
  trickleTimer = setTimeout(() => {
    if (!progress.classList.contains("is-active")) return;
    progressValue += (0.9 - progressValue) * 0.25;
    progress.style.transform = `scaleX(${progressValue.toFixed(3)})`;
    scheduleTrickle();
  }, 450);
}

function startProgress() {
  resetProgress();
  progressValue = 0.08;
  progress.style.transform = `scaleX(${progressValue})`;
  progress.classList.add("is-active");
  progressFrame = requestAnimationFrame(() => {
    progressFrame = 0;
    if (!progress.classList.contains("is-active")) return;
    progressValue = 0.32;
    progress.style.transform = `scaleX(${progressValue})`;
    if (!reducedMotion.matches) progress.classList.add("is-loading");
    scheduleTrickle();
  });
  resetTimer = setTimeout(resetProgress, 8000);
}

document.addEventListener("click", (event) => {
  if (
    event.defaultPrevented ||
    event.button !== 0 ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey
  )
    return;
  const link = event.target.closest?.("a[href]");
  if (!link || link.hasAttribute("download")) return;
  const target = link.getAttribute("target");
  if (target && target !== "_self") return;
  const rawHref = link.getAttribute("href");
  if (!rawHref || rawHref.startsWith("#")) return;
  let url;
  try {
    url = new URL(link.href, location.href);
  } catch {
    return;
  }
  if (
    url.origin !== location.origin ||
    (url.protocol !== "http:" && url.protocol !== "https:") ||
    (url.pathname === location.pathname && url.search === location.search)
  )
    return;
  startProgress();
});

addEventListener("pageshow", resetProgress);
addEventListener("pagehide", resetProgress);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") resetProgress();
});
